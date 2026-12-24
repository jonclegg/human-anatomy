# The muscles, tendons, retinacula, sheaths and bursae of the shoulder, arm and hand (left side; the right is mirrored). Palms face forward.
# The chest muscles, latissimus dorsi and trapezius are in trunkmuscles.py.
import re
import numpy
from shapes import *
from armbones import METACARPALS, FINGER_JOINTS, BACKS
from legmuscles import belly, bundles, tongues, pack, cord, sheath, ribbon, strands, pocket, earlier, BONES, BROAD

def cap(rows, thick, way, tendon): return bundles(tongues(sheet(rows, thick, tendon=tendon, along=170, across=130, edge=0.9), way), way)      # a broad curved muscle, from its lines of fibres


# ---- shoulder and upper arm
def upper_arm():
    out = {}
    # the deltoid: three parts, from the collarbone, the acromion and the spine of the shoulder blade, down to one point on the humerus
    out['Clavicular part of left deltoid'] = cap([[(9.3, 141.1, -0.5), (13.2, 139.2, 1.0), (16.8, 135.2, 1.2), (19.7, 130.8, 0.0), (21.1, 127.2, -1.7), (21.15, 125.2, -2.5)], [(12.4, 141.9, -3.0), (15.6, 140.4, 0.0), (18.7, 135.8, 0.8), (20.5, 131, -0.4), (21.4, 127.2, -2.0), (21.25, 125.0, -2.6)], [(14.9, 141.9, -3.0), (18.3, 140.6, -0.7), (20.9, 136.2, -0.1), (21.5, 131, -0.9), (21.6, 127.2, -2.3), (21.3, 124.9, -2.7)]], [0.45, 1.5, 2.0, 1.8, 1.0, 0.4], (0.5, -0.85, 0), (0.04, 0.12))
    out['Acromial part of left deltoid'] = cap([[(16.4, 141.3, -2.0), (18.9, 140.4, -0.2), (20.9, 136.5, 0.0), (21.8, 131, -1.0), (21.6, 127.5, -2.2), (21.3, 124.8, -2.7)], [(17.2, 141.1, -4.0), (20.0, 140.3, -3.0), (22.1, 136.3, -2.7), (22.4, 131, -2.6), (21.8, 127.4, -2.8), (21.35, 124.6, -2.95)], [(16.6, 140.6, -6.6), (19.4, 139.7, -6.0), (21.7, 135.8, -5.4), (22.3, 131, -4.1), (21.8, 127.3, -3.4), (21.35, 124.4, -3.2)]], [0.5, 1.7, 2.2, 2.0, 1.1, 0.4], (0.25, -0.95, 0), (0.04, 0.17))
    out['Spinal part of left deltoid'] = cap([[(9.2, 137.2, -10.3), (12.8, 134.8, -9.7), (16.9, 131.8, -8.7), (20.0, 128.8, -6.4), (21.3, 126.0, -4.0), (21.25, 124.4, -3.3)], [(12.0, 138.4, -9.3), (15.6, 136.6, -8.9), (19.1, 133.0, -7.6), (21.2, 129.0, -5.6), (21.7, 126, -3.8), (21.3, 124.3, -3.2)], [(15.2, 140.2, -7.5), (18.5, 139.2, -6.7), (21.2, 135.3, -5.4), (22.3, 130.4, -4.1), (21.9, 126.4, -3.3), (21.35, 124.2, -3.1)]], [0.45, 1.8, 2.5, 2.3, 1.2, 0.4], (0.65, -0.7, 0.3), ([0.16, 0.12, 0.05], 0.12))
    # the cuff round the shoulder joint
    out['Left supraspinatus'] = belly([(8.0, 138.9, -9.5, 0.4, 0.3), (9.7, 139.1, -8.5, 1.05, 0.75), (11.8, 139.5, -6.9, 1.2, 0.95), (13.8, 140.0, -5.1, 1.0, 0.75), (15.6, 140.55, -3.9, 0.45, 0.8), (17.3, 140.5, -3.0, 0.3, 0.8), (18.8, 139.6, -2.3, 0.2, 0.6)], (0, 2.2), side=(0, 1, 0))
    out['Left infraspinatus muscle'] = cap([[(7.3, 136.3, -10.8), (10.5, 136.4, -9.8), (13.9, 137.2, -7.9), (17.0, 139.0, -5.5), (19.1, 139.0, -3.6)], [(7.0, 133.5, -11.1), (10.3, 134.2, -10.4), (14.0, 136.2, -8.2), (17.2, 138.3, -5.6), (19.3, 138.3, -3.6)], [(8.4, 129.8, -11.5), (11.1, 131.6, -10.85), (14.1, 134.9, -8.25), (17.3, 137.5, -5.6), (19.4, 137.6, -3.7)]], [0.6, 1.7, 1.7, 0.7, 0.35], (0.85, 0.4, 0.35), (0.0, 0.22))
    out['Left teres minor'] = belly([(11.1, 130.2, -10.2, 0.45, 0.35), (13.2, 132.2, -8.9, 1.05, 0.75), (15.4, 134.4, -7.25, 1.2, 0.9), (17.3, 136.0, -5.6, 0.85, 0.55), (19.2, 136.8, -4.1, 0.5, 0.25)], (0, 1.0), side=(-0.5, 0.8, 0.2))
    out['Left teres major'] = belly([(11.2, 127.5, -9.75, 0.75, 0.35), (12.8, 129.2, -7.8, 1.3, 0.85), (14.5, 131.2, -5.5, 1.25, 0.95), (16.2, 132.8, -3.6, 1.05, 0.6), (17.6, 133.4, -2.7, 1.05, 0.2)], (0, 0.8), side=(-0.5, 0.85, 0))
    out['Left coracobrachialis'] = belly([(13.5, 139.1, -0.8, 0.3, 0.25), (14.6, 136, -1.1, 0.65, 0.65), (16.1, 131.5, -1.8, 0.8, 0.95), (17.9, 127.2, -2.5, 0.65, 0.65), (19.5, 123.6, -3.0, 0.3, 0.2)], (0.4, 0.3))
    out['Short head of left biceps brachii'] = belly([(13.9, 139.3, -0.3, 0.3, 0.2), (15.4, 136, -0.6, 0.4, 0.3), (17.0, 131.5, -0.95, 0.8, 0.75), (18.2, 126.5, -0.9, 1.5, 1.4), (19.3, 121.5, -1.0, 1.65, 1.55), (20.1, 117.8, -1.3, 1.35, 1.2), (20.9, 114.8, -1.15, 0.75, 0.6), (21.8, 112.4, -1.0, 0.4, 0.22), (22.6, 110.6, -1.0, 0.25, 0.15)], (1.6, 2.3))
    long_head = belly([(14.0, 139.85, -3.2, 0.2, 0.15), (15.5, 140.75, -2.4, 0.28, 0.17), (17.2, 140.35, -1.1, 0.28, 0.18), (17.95, 138.6, -0.75, 0.26, 0.2), (18.15, 136, -0.75, 0.28, 0.24), (18.7, 131.7, -0.95, 0.75, 0.65), (20.0, 126.8, -0.75, 1.65, 1.45), (21.2, 121.5, -1.0, 1.7, 1.65), (21.75, 117.8, -1.4, 1.35, 1.25), (22.1, 114.8, -1.55, 0.8, 0.7), (22.6, 111.8, -1.2, 0.5, 0.24), (23.15, 108.8, -1.15, 0.32, 0.2), (23.5, 106.6, -1.35, 0.3, 0.2), (23.6, 105.4, -1.5, 0.35, 0.2)], (4.8, 3.3))
    out['Long head of left biceps brachii'] = long_head
    out['Left brachialis'] = belly([(20.7, 127.8, -2.0, 0.8, 0.35), (21.0, 123.5, -2.8, 2.1, 1.05), (21.15, 119, -3.05, 2.7, 1.3), (21.2, 115.5, -2.95, 2.7, 1.3), (21.5, 112.7, -2.4, 2.3, 1.1), (21.8, 110.2, -1.6, 1.6, 0.65), (22.1, 108.1, -1.9, 0.95, 0.38), (22.35, 106.1, -2.9, 0.55, 0.28)], (0, 2.0))
    out['Lateral head of left triceps brachii'] = belly([(19.4, 135.0, -4.7, 0.35, 0.3), (19.9, 131, -5.0, 0.85, 0.75), (20.9, 126, -5.8, 1.85, 1.95), (21.5, 121, -6.2, 1.9, 2.05), (21.8, 116.5, -6.15, 1.5, 1.4), (22.25, 113.3, -6.05, 0.85, 0.5), (22.1, 111.4, -6.1, 0.62, 0.26), (21.95, 109.9, -5.95, 0.45, 0.2)], (0, 2.5))
    out['Long head of left triceps brachii'] = belly([(14.0, 135.7, -4.6, 0.35, 0.35), (15.2, 133.2, -5.4, 0.75, 0.7), (16.7, 129.5, -6.0, 1.55, 1.45), (18.0, 125.5, -6.5, 2.05, 1.9), (18.95, 120.5, -6.4, 2.05, 1.85), (19.9, 116, -6.3, 1.75, 1.3), (20.45, 113, -6.05, 0.95, 0.48), (20.85, 111.4, -6.1, 0.64, 0.26), (21.05, 109.9, -5.95, 0.46, 0.2)], (0.9, 2.6))
    out['Medial head of left triceps brachii'] = belly([(18.9, 131.5, -4.0, 0.4, 0.35), (18.9, 127, -4.3, 1.3, 0.8), (19.3, 122, -4.8, 1.8, 1.05), (20.1, 117.5, -5.0, 2.4, 1.2), (20.9, 114, -5.1, 2.5, 0.95), (21.4, 111.6, -5.6, 1.7, 0.4), (21.45, 110.4, -5.6, 0.9, 0.15)], (0, 1.0))
    return out


# ---- forearm: the rows begin at the elbow; the tendons go on into the hand
def along_finger(k, face, clear, segments, aside=0.0, from_=0.3):
    """points on the back ('back') or in front ('palm') of a metacarpal bone and its finger (k 0: the thumb), this far clear of them; aside: toward the thumb's side"""
    out = []; base, head, *_ = METACARPALS[k]; sign = 1 if face == 'back' else -1; b, h = vec(base), vec(head); thick = 0.72 if k == 0 else [0, 0.72, 0.74, 0.62, 0.6][k]
    def put(p, way, deep): way = unit(way); up = unit(sign * BACKS[k] - (sign * BACKS[k] @ way) * way); side = unit(vec(1, 0, 0) - way[0] * way - (up[0] * up)) if k else unit(numpy.cross(way, up) * sign); out.append(p + up * (deep + clear) + side * aside)
    for t, share in ((from_, 0.92), (0.65, 0.88), (0.97, 1.1)): put(b + (h - b) * t, h - b, thick * share)
    joints = [vec(j) for j in FINGER_JOINTS[k]]; half = [(0.5, 0.44, 0.4), (0.46, 0.38, 0.3), (0.48, 0.38, 0.3), (0.44, 0.35, 0.28), (0.4, 0.32, 0.25)][k]
    for n, (a, z) in enumerate(zip(joints[:segments], joints[1:segments + 1])): put((a + z) / 2, z - a, half[n] * 0.9); put(z - unit(z - a) * 0.12, z - a, half[n + 1] * 1.12)
    return out
def forearm():
    out = {}
    out['Left brachioradialis'] = belly([(22.3, 119.8, -4.0, 0.3, 0.45), (23.7, 115.5, -3.6, 0.7, 1.05), (25.0, 111, -2.2, 1.2, 1.4), (25.8, 107, -1.0, 1.75, 1.35, -35), (26.3, 103, -0.7, 1.7, 1.3, -45), (26.75, 98.5, -0.4, 1.05, 0.8, -45), (27.2, 94, 0.15, 0.45, 0.35, -40), (27.85, 90, 0.9, 0.3, 0.16, -60), (28.5, 86.7, 1.6, 0.32, 0.13, -80)], (0, 2.4))
    out['Left extensor carpi radialis longus'] = belly([(23.3, 115.4, -4.6, 0.3, 0.3), (24.6, 112, -4.2, 0.75, 0.7), (25.8, 107.5, -3.8, 1.0, 1.1), (26.6, 103, -3.0, 0.85, 1.1), (27.05, 98.5, -1.75, 0.55, 0.65), (27.4, 94.5, -0.65, 0.25, 0.32), (27.8, 90, 0.1, 0.24, 0.15), (27.95, 87.2, 0.35, 0.25, 0.13), (28.1, 85, 0.85, 0.25, 0.13), (28.05, 83.1, 1.2, 0.3, 0.13)], (0.3, 4.6))
    out['Left extensor carpi radialis brevis'] = belly([(24.7, 111.6, -4.7, 0.3, 0.3), (25.0, 108, -4.6, 0.7, 0.65), (25.3, 103.5, -3.6, 0.95, 0.9, 30), (25.9, 98.5, -2.7, 1.1, 0.75, 45), (26.5, 94.2, -1.6, 0.5, 0.42, 40), (27.15, 90.3, -0.3, 0.24, 0.18), (27.45, 87.2, 0.05, 0.25, 0.12), (27.3, 85, 0.65, 0.25, 0.13), (26.9, 82.9, 0.95, 0.3, 0.13)], (0.3, 4.2))
    # the extensors of the fingers: one belly, four tendons over the back of the hand
    digits = belly([(24.6, 111.3, -4.95, 0.3, 0.25), (24.7, 107.5, -5.2, 0.75, 0.6), (25.1, 103, -4.8, 1.15, 0.7, 8), (25.6, 98, -3.6, 1.2, 0.65, 10), (25.8, 93.5, -2.35, 1.05, 0.6, 10), (26.1, 90, -0.95, 0.8, 0.36), (26.35, 87, -0.15, 0.65, 0.14), (26.3, 85.2, 0.35, 0.75, 0.12)], (0.4, 2.3))
    back = lambda n, x, segments=2, **more: [(26.35 + 0.28 * (1.5 - n), 86.4, -0.05), (x, 84.0, 0.72), *along_finger(n + 1, 'back', 0.16, segments, aside=(0.15, 0, 0, 0.16)[n], **more)]
    out['Left extensor digitorum'] = digits.join(*[cord(back(n, x), numpy.array([0.2, 0.24, 0.27, 0.3, 0.34, 0.34, 0.32, 0.26, 0.24][:len(back(n, x))]) * (0.65, 1, 1, 0.7)[n], 0.1, land=True) for n, x in enumerate((27.3, 26.4, 25.6, 24.9))], k=0.12)
    out['Left extensor digiti minimi'] = belly([(24.45, 110.6, -5.0, 0.2, 0.2), (24.2, 106.5, -4.8, 0.4, 0.4), (24.35, 102.5, -4.1, 0.5, 0.55), (24.55, 98, -3.2, 0.55, 0.6), (24.7, 93.8, -2.05, 0.45, 0.42), (24.6, 90, -0.95, 0.24, 0.2), (25.1, 87.2, 0.2, 0.18, 0.12), (24.8, 85.2, 0.8, 0.18, 0.11), (24.3, 83.0, 1.6, 0.18, 0.1), *[(*p, 0.15, 0.1) for p in along_finger(4, 'back', 0.16, 1, -0.3)[1:]]], (0, 7.4))
    out['Humeral head of left extensor carpi ulnaris'] = belly([(24.35, 111.3, -4.9, 0.25, 0.2), (23.8, 107.8, -5.5, 0.6, 0.45), (23.4, 103, -4.9, 0.85, 0.6, -10), (23.4, 98, -3.6, 0.85, 0.55, -10), (23.55, 93.8, -1.9, 0.55, 0.38), (23.85, 90, -0.4, 0.26, 0.18), (24.2, 87, 0.28, 0.24, 0.14), (24.1, 85.2, 0.95, 0.22, 0.14), (24.05, 83.4, 1.75, 0.25, 0.15)], (1.0, 3.4))
    out['Ulnar head of left extensor carpi ulnaris'] = belly([(22.7, 103.2, -4.5, 0.3, 0.2), (22.65, 98.8, -3.0, 0.55, 0.42), (23.0, 94.2, -1.4, 0.48, 0.4), (23.45, 90.3, 0.0, 0.24, 0.22), (23.85, 87, 0.75, 0.18, 0.14), (23.8, 85, 1.4, 0.18, 0.13), (23.95, 83.2, 2.0, 0.22, 0.14)], (0, 3.2))
    out['Left anconeus'] = belly([(24.2, 111.0, -4.8, 0.3, 0.25), (23.4, 109, -5.5, 1.05, 0.5), (22.8, 106.5, -5.6, 1.15, 0.55), (22.75, 104, -4.9, 0.7, 0.4), (22.9, 101.8, -4.0, 0.3, 0.15)], (0.4, 0.1), lift=False)
    out['Left supinator'] = belly([(24.6, 110.7, -4.4, 0.35, 0.25), (24.4, 108.3, -3.55, 1.3, 0.9), (24.4, 105.5, -2.75, 1.35, 1.05), (24.95, 102, -2.2, 1.25, 1.0), (25.35, 99, -1.85, 0.95, 0.75)], (0.3, 0))
    # the deep muscles behind, to the thumb and the forefinger
    out['Left abductor pollicis longus'] = belly([(23.9, 102.2, -3.0, 0.3, 0.3), (24.3, 99, -2.6, 0.95, 0.75), (25.1, 95.5, -2.0, 1.15, 0.75, 10), (26.0, 92.6, -1.45, 1.0, 0.55, 15), (27.1, 90.2, -0.65, 0.5, 0.32, 25), (28.05, 88, 0.3, 0.26, 0.17, 45), (28.75, 86.2, 1.35, 0.24, 0.15, 60), (29.15, 84.8, 2.05, 0.25, 0.15, 60), (29.3, 84.1, 2.5, 0.28, 0.14, 60)], (0, 3.5))
    thumb = along_finger(0, 'back', 0.1, 2)
    out['Left extensor pollicis brevis'] = belly([(25.0, 94.7, -1.0, 0.25, 0.25), (25.5, 92.6, -0.95, 0.6, 0.48), (26.4, 90.4, -0.7, 0.48, 0.34), (27.6, 88.2, 0.0, 0.22, 0.15, 30), (28.45, 86.3, 0.95, 0.2, 0.12, 50), (28.95, 85.0, 1.6, 0.2, 0.12, 50), *[(*(p + vec(0.05, 0.22, 0.12)), 0.2, 0.1, 45) for p in thumb[1:3]], (*(thumb[3] * 0.7 + thumb[2] * 0.3 + vec(0, 0.1, 0.05)), 0.22, 0.1, 45)], (0, 5.6))
    out['Left extensor pollicis longus'] = belly([(23.85, 98.9, -2.2, 0.25, 0.2), (24.1, 96, -1.6, 0.6, 0.5), (24.5, 93, -1.0, 0.7, 0.52), (25.2, 90.3, -0.6, 0.48, 0.34), (26.2, 88.3, -0.25, 0.2, 0.15), (26.9, 87, -0.03, 0.18, 0.12), (27.85, 85.3, 0.55, 0.18, 0.11), (28.9, 84.0, 1.5, 0.18, 0.11, 40), *[(*(p + vec(-0.05, -0.2, -0.12)), 0.2, 0.1, 45) for p in thumb[1:3]], (*thumb[3], 0.22, 0.1, 45), (*thumb[4], 0.24, 0.1, 45)], (0, 7.6))
    finger = along_finger(1, 'back', 0.16, 2, -0.24)
    out['Left extensor indicis'] = belly([(24.1, 92.0, -0.35, 0.2, 0.2), (24.7, 90, -0.1, 0.5, 0.42), (25.3, 88.2, 0.05, 0.42, 0.34), (25.95, 86.7, 0.1, 0.2, 0.13), (27.0, 84.2, 0.72, 0.18, 0.11), *[(*p, 0.14, 0.1) for p in finger]], (0, 8.6))
    # in front
    out['Humeral head of left pronator teres'] = belly([(19.4, 112.0, -3.2, 0.4, 0.3), (20.8, 109.8, -1.7, 0.85, 0.65), (22.7, 106.8, -0.6, 1.2, 0.65), (24.4, 103.3, -0.35, 1.2, 0.5), (25.7, 99.8, -0.65, 0.95, 0.3), (26.3, 98.2, -1.1, 0.7, 0.18)], (0.5, 1.6), side=(0.75, 0.6, 0))
    out['Ulnar head of left pronator teres'] = belly([(21.4, 108.0, -2.1, 0.25, 0.2), (22.5, 106.3, -1.8, 0.55, 0.38), (24.2, 103.6, -1.0, 0.85, 0.4), (25.5, 100.5, -0.95, 0.7, 0.24), (26.3, 98.5, -1.25, 0.45, 0.13)], (0, 1.2), side=(0.75, 0.6, 0))
    out['Left flexor carpi radialis'] = belly([(19.1, 111.4, -3.0, 0.3, 0.25), (20.3, 108, -1.0, 0.85, 0.65), (22.0, 103.5, 0.3, 1.2, 0.75), (23.6, 98.5, 1.5, 1.3, 0.62), (24.8, 94, 2.35, 0.9, 0.42), (26.0, 90, 3.0, 0.32, 0.2), (26.95, 87, 3.6, 0.27, 0.19), (27.5, 85.2, 3.5, 0.24, 0.17), (27.75, 83.3, 2.95, 0.22, 0.15)], (0.3, 3.6))
    out['Left palmaris longus'] = belly([(18.8, 111.1, -3.1, 0.25, 0.25), (19.4, 107.5, -1.0, 0.65, 0.7), (20.6, 103.5, 0.3, 0.72, 0.75), (22.1, 98.5, 1.6, 0.55, 0.48), (23.7, 93.5, 2.5, 0.27, 0.16), (25.2, 89.3, 3.35, 0.27, 0.1), (25.95, 86.8, 4.0, 0.32, 0.08), (26.3, 84.8, 4.25, 0.42, 0.08), (26.4, 84.0, 4.42, 0.5, 0.07)], (0.3, 4.5), lift=False)
    # its tendon opens in the palm into a fan of fibres, gathered into a slip for each finger; a few run across
    tips = [vec(METACARPALS[k][1]) + vec(0, 0.5, 1.53) for k in (1, 2, 3, 4)]; top = lambda n, u: vec(26.4 + 0.28 * (1.5 - n) + 0.12 * u, 84.3, 4.4)
    def fan(n, u, t): middle = (1 - t) * top(n, 0) + t * tips[n] + vec(0, 0, (1.25 + 0.4 * (n == 3)) * t * (1 - t)); return middle + vec(u * float(numpy.interp(t, [0, 0.5, 0.75, 1, 1.15], [0.12, 0.52, 0.5, 0.3, 0.42])), 0, -0.25 * max(0, t - 0.95) * 5 * abs(u))
    lines = [[fan(n, u, t) for t in (0, 0.25, 0.5, 0.75, 1, 1.13)] for n in range(4) for u in (-1, -0.5, 0, 0.5, 1)]; cross = [[fan(n, u, t) - vec(0, 0, 0.03) for n in range(4) for u in (1, -1)] for t in (0.72, 0.82, 0.93)]
    palm = strands(lines + cross, [[0.09, 0.12, 0.16, 0.14, 0.1, 0.05]] * 20 + [[0.07] * 8] * 3, [[0.085, 0.085, 0.08, 0.08, 0.07, 0.055]] * 20 + [[0.055] * 8] * 3, (0, 0.1, 1)); out['Left palmaris longus'] = out['Left palmaris longus'].join(palm, k=0.1)
    out['Humeral head of left flexor carpi ulnaris'] = belly([(18.6, 110.3, -4.2, 0.25, 0.3), (18.95, 106.5, -2.9, 0.6, 1.1), (19.6, 102.5, -1.8, 0.75, 1.3, 95 - 90), (20.9, 98, -0.6, 0.75, 1.2), (22.2, 94, 0.45, 0.6, 0.75), (23.2, 90.5, 1.6, 0.33, 0.38), (23.9, 87.6, 2.6, 0.25, 0.24), (24.35, 85.1, 3.4, 0.32, 0.25)], (0.3, 1.8))
    out['Ulnar head of left flexor carpi ulnaris'] = belly([(21.0, 109.8, -5.3, 0.4, 0.25), (20.5, 106.5, -4.6, 1.1, 0.5, -30), (21.0, 103, -3.6, 1.3, 0.65, -22), (21.7, 98.5, -2.1, 1.15, 0.52, -15), (22.4, 94.5, -0.6, 0.5, 0.42), (23.0, 90.8, 0.9, 0.32, 0.32), (23.4, 88.3, 1.8, 0.2, 0.2)], (0.2, 1.0))
    # the flexors of the fingers: through the carpal tunnel, the deep ones to the last bones, the superficial ones to the middle bones
    pads = lambda n, z, spread, clear, segments: [(25.9 + spread * (1.5 - n), 86.6, z), (26.15 + spread * 1.15 * (1.5 - n), 84.7, z + 0.1), *along_finger(n + 1, 'palm', clear, segments, from_=0.35)]
    superficial = belly([(19.2, 110.9, -3.6, 0.3, 0.3), (20.3, 107.5, -2.3, 1.05, 1.0), (21.3, 103.5, -1.0, 1.45, 1.3), (22.5, 98.5, 0.35, 1.55, 1.0, 20), (23.8, 93.5, 1.7, 1.25, 0.65), (24.9, 90, 2.6, 0.75, 0.36), (25.7, 87.2, 3.35, 0.62, 0.17), (25.9, 86.2, 3.5, 0.62, 0.14)], (0.4, 2.4))
    out['Humero-ulnar head of left flexor digitorum superficialis'] = superficial.join(*[cord(pads(n, 3.5, 0.36, 0.42, 1), [0.18, 0.18, 0.2, 0.22, 0.24, 0.24, 0.26], [0.13, 0.13, 0.12, 0.12, 0.11, 0.1, 0.09], land=True) for n in range(4)], k=0.1)
    out['Radial head of left flexor digitorum superficialis'] = belly([(24.2, 104, -1.0, 0.3, 0.25), (24.9, 101, -0.2, 0.9, 0.48), (25.1, 97.5, 0.5, 1.1, 0.62, -35), (25.3, 93.5, 1.6, 0.85, 0.55, -30), (25.7, 90, 2.55, 0.42, 0.28), (26.42, 87.2, 3.42, 0.16, 0.15), (26.5, 86.2, 3.55, 0.14, 0.13)], (0, 2.2))
    deep = belly([(22.0, 107.2, -2.6, 0.4, 0.3), (22.2, 103.5, -1.9, 1.25, 1.25), (23.1, 98.5, -0.3, 1.65, 1.15), (24.3, 93.5, 1.0, 1.3, 0.75), (25.2, 90, 2.05, 0.85, 0.38), (25.85, 87.2, 2.95, 0.68, 0.18), (26.0, 86.2, 3.1, 0.68, 0.14)], (0, 2.4))
    out['Left flexor digitorum profundus'] = deep.join(*[cord([*pads(n, 3.08, 0.4, 0.16, 2)], [0.18, 0.18, 0.19, 0.2, 0.2, 0.2, 0.2, 0.19, 0.2], [0.14, 0.14, 0.13, 0.13, 0.12, 0.12, 0.11, 0.1, 0.09], land=True) for n in range(4)], k=0.1)
    out['Left flexor pollicis longus'] = belly([(24.8, 101.8, -1.0, 0.3, 0.2), (25.4, 98, -0.65, 0.75, 0.5), (26.1, 93.6, 0.3, 0.8, 0.58), (26.45, 90, 2.0, 0.42, 0.32), (26.7, 88.6, 2.65, 0.28, 0.22), (26.95, 87.2, 3.05, 0.24, 0.18), (27.2, 85.0, 3.25, 0.22, 0.17), *[(*p, 0.22, 0.15, -40) for p in along_finger(0, 'palm', 0.16, 2, from_=0.45)]], (0, 9.5))
    out['Left pronator quadratus'] = belly([(23.8, 89.9, 0.8, 2.0, 0.2), (24.5, 89.8, 1.3, 2.3, 0.36), (25.6, 89.7, 1.6, 2.4, 0.45), (26.7, 89.6, 1.75, 2.35, 0.4), (27.6, 89.4, 1.5, 2.1, 0.25)], (0.6, 0), side=(-0.16, 1, -0.4))
    return out


# ---- the hand's own muscles
def hand():
    out = {}; group = lambda parts: parts[0].join(*parts[1:]); thumb_joint = vec(FINGER_JOINTS[0][0]); palmwise = (0.6, 0.75, 0)
    small = dict(depth=0.0, lift=False, ragged=0.25, step=0.05)
    out['Left abductor pollicis brevis'] = belly([(27.4, 85.0, 3.9, 0.35, 0.22), (28.6, 84.6, 4.35, 0.85, 0.42), (30.0, 83.5, 4.95, 0.8, 0.45), (31.3, 82.1, 5.4, 0.32, 0.2)], (0.2, 0.4), side=palmwise, **small)
    out['Left opponens pollicis'] = belly([(27.8, 84.7, 3.45, 0.4, 0.25), (28.9, 84.1, 3.9, 0.95, 0.5), (30.2, 82.9, 4.6, 0.95, 0.45), (31.0, 81.9, 5.0, 0.5, 0.25)], (0.2, 0.1), side=palmwise, **small)
    out['Superficial head of left flexor pollicis brevis'] = belly([(27.0, 84.2, 4.0, 0.35, 0.22), (28.4, 83.4, 4.6, 0.7, 0.45), (29.9, 82.2, 5.15, 0.62, 0.45), (31.05, 81.35, 5.6, 0.28, 0.22)], (0.2, 0.4), side=palmwise, **small)
    out['Deep head of left flexor pollicis brevis'] = belly([(26.9, 83.8, 3.2, 0.3, 0.25), (28.3, 83.2, 3.85, 0.55, 0.42), (29.6, 82.2, 4.45, 0.45, 0.38), (30.4, 81.6, 4.75, 0.28, 0.22)], (0.2, 0.6), side=palmwise, **small)
    out['Oblique head of left adductor pollicis'] = belly([(26.7, 83.2, 3.0, 0.45, 0.3), (28.0, 82.4, 3.35, 0.85, 0.5), (29.6, 81.5, 3.95, 0.7, 0.48), (31.05, 80.8, 4.6, 0.28, 0.26)], (0.1, 0.4), side=palmwise, **small)
    out['Transverse head of left adductor pollicis'] = belly([(27.2, 80.6, 3.5, 1.85, 0.25), (28.4, 80.65, 3.6, 1.6, 0.45), (29.8, 80.7, 4.0, 0.95, 0.45), (31.05, 80.5, 4.55, 0.32, 0.26)], (0.1, 0.4), side=(0, 1, 0), **small)
    out['Abductor digiti minimi of left hand'] = belly([(24.2, 84.1, 3.3, 0.35, 0.35), (23.65, 82.5, 3.4, 0.68, 0.72), (23.2, 80.4, 3.8, 0.62, 0.68), (23.1, 78.0, 4.3, 0.26, 0.26)], (0.2, 0.5), **small)
    out['Flexor digiti minimi brevis of left hand'] = belly([(25.0, 83.7, 3.7, 0.3, 0.25), (24.4, 82.2, 4.1, 0.52, 0.42), (23.95, 80.2, 4.55, 0.48, 0.4), (23.45, 78.1, 4.85, 0.24, 0.2)], (0.2, 0.5), **small)
    out['Opponens digiti minimi of left hand'] = belly([(25.0, 83.6, 3.3, 0.3, 0.2), (24.35, 82.2, 3.5, 0.62, 0.42), (23.85, 80.6, 3.8, 0.5, 0.52), (23.6, 79.3, 3.95, 0.3, 0.35)], (0.1, 0.1), **small)
    ray = lambda k, t: vec(METACARPALS[k][0]) + t * (vec(METACARPALS[k][1]) - vec(METACARPALS[k][0])); between = lambda k, t, back: tuple((ray(k, t) + ray(k + 1, t)) / 2 + vec(0, 0, -back)); base = lambda k, side: tuple(vec(FINGER_JOINTS[k][0]) + vec(side * 0.68, -0.35, 0.05))
    first = belly([(28.9, 83.3, 2.6, 0.35, 0.25), (29.7, 81.6, 3.0, 1.0, 0.5), (30.1, 79.8, 3.3, 0.95, 0.5), (30.25, 77.9, 3.6, 0.4, 0.32), (*base(1, 1), 0.15, 0.2)], (0, 0.9), **small)
    out['Dorsal interossei of left hand'] = group([first] + [belly([(*between(k, 0.12, 0.35), 0.28, 0.25), (*between(k, 0.35, 0.2), 0.72, 0.45), (*between(k, 0.65, 0.15), 0.72, 0.42), (*between(k, 0.9, 0.05), 0.3, 0.26), (*base(*end), 0.12, 0.18)], (0, 0.9), **small) for k, end in ((1, (2, 1)), (2, (2, -1)), (3, (3, -1)))])
    out['Palmar interossei of left hand'] = group([belly([(*(ray(k, 0.18) + vec(side * 0.35, 0, 0.5)), 0.2, 0.2), (*(ray(k, 0.45) + vec(side * 0.45, 0, 0.45)), 0.36, 0.34), (*(ray(k, 0.78) + vec(side * 0.7, 0, 0.22)), 0.24, 0.26), (*(ray(k, 0.95) + vec(side * 0.92, 0, 0.25)), 0.16, 0.2), (*base(k, side), 0.12, 0.16)], (0, 0.9), **small) for k, side in ((1, -1), (3, 1), (4, 1))])
    out['Lumbricals of left hand'] = group([belly([(26.8 - 0.42 * n, 83.3, 3.55, 0.14, 0.13), (*(ray(n + 1, 0.5) + vec(0.45, 0, 1.15)), 0.3, 0.26), (*(ray(n + 1, 0.92) + vec(0.72, 0, 0.75)), 0.2, 0.18), (*(vec(FINGER_JOINTS[n + 1][0]) + vec(0.72, -0.7, 0.3)), 0.12, 0.13)], (0.1, 0.9), **small) for n in range(4)])
    return out
HAND = ('Left abductor pollicis brevis', 'Left opponens pollicis', 'Superficial head of left flexor pollicis brevis', 'Deep head of left flexor pollicis brevis', 'Oblique head of left adductor pollicis', 'Transverse head of left adductor pollicis', 'Left abductor pollicis longus', 'Left extensor digiti minimi', 'Left extensor indicis', 'Left extensor pollicis brevis', 'Left extensor pollicis longus', 'Left flexor pollicis longus', 'Left palmaris longus')

RANK = {'Lumbricals of left hand': 1, 'Left coracobrachialis': 2, 'Left brachialis': 2, 'Medial head of left triceps brachii': 2, 'Left supraspinatus': 1, 'Left infraspinatus muscle': 2, 'Left teres minor': 2, 'Left teres major': 2, 'Clavicular part of left deltoid': 4, 'Acromial part of left deltoid': 4, 'Spinal part of left deltoid': 4,
    'Left supinator': 1, 'Left pronator quadratus': 1, 'Left abductor pollicis longus': 2, 'Left extensor pollicis brevis': 2, 'Left extensor pollicis longus': 2, 'Left extensor indicis': 2, 'Left flexor digitorum profundus': 2, 'Left flexor pollicis longus': 2,
    'Left brachioradialis': 4, 'Left extensor carpi radialis longus': 4, 'Left extensor digitorum': 4, 'Left extensor digiti minimi': 4, 'Humeral head of left extensor carpi ulnaris': 4, 'Left anconeus': 4, 'Humeral head of left pronator teres': 4, 'Left flexor carpi radialis': 4, 'Left palmaris longus': 4, 'Humeral head of left flexor carpi ulnaris': 4, 'Ulnar head of left flexor carpi ulnaris': 4,
    'Dorsal interossei of left hand': 1, 'Palmar interossei of left hand': 1, 'Oblique head of left adductor pollicis': 2, 'Transverse head of left adductor pollicis': 2, 'Left opponens pollicis': 2, 'Opponens digiti minimi of left hand': 2, 'Left abductor pollicis brevis': 4, 'Superficial head of left flexor pollicis brevis': 4, 'Abductor digiti minimi of left hand': 4, 'Flexor digiti minimi brevis of left hand': 4}      # the others: 3

# ---- small parts. The tendons' sleeves at the wrist: where each runs, its half-widths across and through
SHEATHS = {'- abd. pollicis longus - ext. pollicis brevis': ('hand', [(27.75, 88.4, 0.05), (28.35, 87, 0.75), (28.8, 85.9, 1.4), (29.1, 84.9, 1.85)], [0.36, 0.42, 0.42, 0.34], [0.22, 0.24, 0.24, 0.22]), 'of extensor carpi ulnaris': ('arm', [(24.05, 87.9, 0.05), (24.2, 87, 0.28), (24.1, 85.8, 0.7), (24.05, 84.8, 1.2)], 0.33, 0.24),
    'of extensor digiti minimi manus': ('hand', [(25.05, 87.7, 0.05), (25.1, 86.8, 0.3), (24.8, 85.2, 0.8), (24.3, 83.0, 1.6), (24.0, 81.0, 2.1)], 0.27, 0.2), 'of extensor digitorum and extensor indicis': ('arm', [(26.25, 88.1, -0.35), (26.35, 87, -0.12), (26.3, 85.4, 0.32), (26.3, 83.8, 0.7)], [0.8, 0.84, 0.95, 1.2], [0.27, 0.27, 0.25, 0.22]),
    'of extensor pollicis longus': ('hand', [(26.5, 87.8, -0.15), (26.95, 86.9, 0.0), (27.85, 85.3, 0.55), (28.8, 84.1, 1.4)], 0.27, 0.2), 'of extensors carpi radialis': ('arm', [(27.55, 88.3, 0.05), (27.7, 87.2, 0.2), (27.7, 85.4, 0.7)], [0.5, 0.56, 0.6], 0.22),
    'of flexor carpi radialis': ('arm', [(26.6, 88.1, 3.38), (26.95, 87, 3.6), (27.4, 85.4, 3.55)], 0.36, 0.28), 'of flexor pollicis longus': ('hand', [(26.75, 88.2, 2.5), (26.95, 87.2, 3.0), (27.2, 85.0, 3.25), *[tuple(p) for p in along_finger(0, 'palm', 0.16, 1, from_=0.45)]], 0.31, 0.25)}
BURSAE = {'bicipitoradial bursa': ((23.4, 105.0, -1.95), (24.2, 106.6, -1.2)), 'subacromial bursa': ((14.9, 140.4, -4.9), (17.6, 141.0, -2.4)), 'subcutaneous acromial bursa': ((14.7, 141.2, -6.4), (17.5, 141.85, -2.5)), 'subdeltoid bursa': ((18.8, 137.7, -3.6), (20.2, 140.4, -1.0)), 'subtendinous bursa of infraspinatus': ((17.0, 137.5, -5.6), (19.0, 139.2, -4.4)),
    'subtendinous bursa of teres major': ((17.0, 131.6, -3.1), (18.0, 133.6, -2.3)), 'subtendinous bursa of triceps brachii': ((20.6, 110.7, -5.85), (22.4, 112.3, -5.2))}
def small_parts(body, made, sacs):
    bone = lambda n: body.bones[f'Left {n}']; sleeves = {name: sheath(points, wide, deep) for name, (_, points, wide, deep) in SHEATHS.items()}
    for name, (group, *_) in SHEATHS.items(): body.muscle(f'Left tendon sheath {name}', sleeves[name], group, voxel=0.045)
    for name in BURSAE: body.add(f'Left {name}', sacs[name], 'muscles', 'arm', voxel=0.045)
    def band(name, points, wide, under): body.add(name, ribbon(points, wide, under), 'muscles', 'arm', voxel=0.045)
    band('Extensor retinaculum of left wrist', [(28.9, 87.0, 1.5), (28.5, 86.8, 0.3), (27.3, 86.5, -0.4), (25.6, 86.0, -0.3), (24.3, 85.5, 0.3), (23.7, 85.1, 1.4)], [1.0, 1.15, 1.2, 1.2, 1.15, 1.0], [bone('radius'), bone('ulna'), bone('triquetral')] + [shape for name, shape in sleeves.items() if 'flexor' not in name])
    band('Flexor retinaculum of left wrist', [(24.1, 84.5, 3.6), (24.7, 84.55, 3.85), (25.6, 84.65, 4.05), (26.6, 84.7, 4.1), (27.7, 84.75, 3.95), (28.7, 84.7, 3.45)], [0.6, 1.0, 1.3, 1.4, 1.3, 0.95], [bone(n) for n in ('scaphoid', 'trapezium', 'hamate', 'pisiform')] + [sleeves['of flexor pollicis longus'], made['Humero-ulnar head of left flexor digitorum superficialis'], made['Left flexor carpi radialis'], box((26.1, 84.9, 3.0), (1.3, 1.3, 0.55), round=0.3)])

BROAD |= {'Spinal part of left deltoid', 'Acromial part of left deltoid', 'Clavicular part of left deltoid', 'Medial head of left triceps brachii', 'Left pronator quadratus'}
def add(body):
    before = earlier(body); BONES[:] = [shape for name, shape in body.bones.items() if not re.search(r'\bright\b', name, re.I)]; made = {**upper_arm(), **forearm(), **hand()}
    firm = BONES + [part['shape'] for name, part in body.parts.items() if part['layer'] == 'muscles' and not re.search(r'\bright\b', name, re.I)]; sacs, made = pocket(made, BURSAE, firm)
    rank = {name: RANK.get(name, 3) for name in made}
    for name, shape in pack(made, rank).items():
        group = 'hand' if name in HAND or re.search('of left hand$', name) else 'arm'; body.muscle(name, shape, group, under=[n for n in before(shape) if not (name.startswith('Long head of left biceps') and 'pectoralis' in n)], voxel=0.05 if group == 'hand' or 'digitorum' in name else 0.06 if 'carpi' in name or 'pronator' in name else 0.08)
    small_parts(body, made, sacs)
