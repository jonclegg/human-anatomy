# Meshes the head, hair, hand and foot on their own, for looking over: python scripts/v3/facetest.py <folder> [face,hair,brows,hand,foot] [male,female] [voxel]
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2'))
import numpy, shapes, finemesh, face, senses
from store import write

if __name__ == '__main__':
    folder, kinds, sexes, voxel = [*sys.argv[1:], *['', 'face,hair,hand,foot', 'male,female', '0.07'][len(sys.argv) - 1:]]; os.makedirs(folder, exist_ok=True)
    for sex in sexes.split(','):
        rows = []
        for kind in kinds.split(','):
            if kind == 'face': shape = face.face(sex, senses.EAR)
            elif kind in ('hair', 'brows'): shape = getattr(face, kind)(face.face(sex), sex)
            else: import handsfeet; shape = handsfeet.hand(sex) if kind == 'hand' else handsfeet.foot(sex)
            points, faces = finemesh.mesh(shape, 0.035 if kind == 'brows' else float(voxel), workers=12); rows.append((dict(name={'hand': 'Left hand', 'foot': 'Left foot', 'brows': 'hair of the brows'}.get(kind, kind), layer='skin', group='skin'), shapes.smooth(points, faces, 1), faces, numpy.zeros(len(faces), numpy.uint32)))
        write(f'{folder}/{sex}', rows)
