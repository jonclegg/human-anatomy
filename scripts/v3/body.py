# The parts list: each module adds its parts here; build.py turns them into meshes.
import re
import shapes
from shapes import fit

VOXEL = {'skeleton': 0.07, 'muscles': 0.085, 'organs': 0.08, 'vessels': 0.05, 'nerves': 0.05, 'skin': 0.2}


class Body:
    """add(name, shape, layer, ...): one structure. A name with Left or left in it and paired=True is modelled on the left and mirrored for the right."""

    def __init__(self): self.parts, self.bones = {}, {}

    def add(self, name, shape, layer, group=None, voxel=None, paired=None, only=None, smooth=2, sheet=False):
        """shape: a Shape. voxel: the size of the smallest detail kept, cm / 2. paired: mirror it (default: when the name says left)
        only: 'male' or 'female'; smooth: rounds of smoothing (0 keeps edges sharp)"""
        if name in self.parts: raise ValueError(f'{name} is modelled twice')
        paired = bool(re.search(r'\bleft\b', name, re.I)) if paired is None else paired
        self.parts[name] = dict(name=name, shape=shape, layer=layer, group=group, voxel=voxel or VOXEL[layer], only=only, smooth=smooth)
        if paired:
            twin = re.sub(r'\bLeft\b', 'Right', re.sub(r'\bleft\b', 'right', name))
            if twin == name: raise ValueError(f'{name} is paired but names no side')
            self.parts[twin] = dict(self.parts[name], name=twin, shape=shape.mirror(), twin=name)
        return shape

    def bone(self, name, shape, group=None, **more):
        """a bone or cartilage: other parts can be fitted against it (near)"""
        self.add(name, shape, 'skeleton', group, **more); self.bones[name] = shape
        twin = re.sub(r'\bLeft\b', 'Right', re.sub(r'\bleft\b', 'right', name))
        if twin in self.parts and twin != name: self.bones[twin] = self.parts[twin]['shape']
        return shape

    def near(self, shape, reach=0.3, layers=('skeleton',), but=()):
        """the parts already added whose boxes come near this shape's (but: names, or a pattern, to leave out)"""
        out = []
        for part in self.parts.values():
            if part['layer'] not in layers or part['shape'] is shape or (re.search(but, part['name']) if isinstance(but, str) and but else part['name'] in but): continue
            if layers == ('skeleton',) and part['name'] not in self.bones: continue
            o = part['shape']
            if (o.lo - reach <= shape.hi).all() and (o.hi + reach >= shape.lo).all(): out.append(o)
        return out

    def muscle(self, name, shape, group=None, gap=0.03, under=(), **more):
        """a muscle, cut to lie against the bones near it and against the muscles named in `under` (those deeper than it)"""
        bones = self.near(shape); deep = [self.parts[n]['shape'] for n in under]
        return self.add(name, fit(shape, bones + deep, gap), 'muscles', group, **more)
