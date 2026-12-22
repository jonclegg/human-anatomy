# Builds the male body's structures from the atlas: chooses what is shown, names it the site's way, sorts it into layers,
# puts right what the atlas has wrong, and fills what it lacks from BodyParts3D (the same man, so by a shift alone).
# Every change to the atlas's own geometry is listed here with its reason. Nothing is stretched to fit anything else.
# Usage: python prepare.py <build folder>     reads atlas and bodyparts3d, writes male
import re, sys
from collections import defaultdict
import numpy
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from names import site_name
from press import press_out
from store import Store, write

# ---------- what is left out ----------
LEFT_OUT = re.compile('|'.join([
    r'\?', r"^Central canal'$",                                                                # unnamed pieces; the canal twice
    r'fascia\b(?!e)', r'intermuscular septum', r'tendon sheath', r'[Ss]ynovial sheath', r'fibrous sheath',  # wrappings that would hide what they wrap
    r'^Pleura$', r'omentum$', r'^Mucosa of stomach', r'^Liver$',                              # linings; the liver is shown by its segments
    r'^Palmar aponeurosis', r'^Superficial transverse metacarpal',                            # a glove over the whole hand: the palmaris longus carries the true aponeurosis
    r'[Tt]riradiate cartilage',                                                                # a child's
    r'^Kidney', r'^Renal pelvis', r'^Intrarenal', r'^Hepatic veins$', r'^Hepatic portal vein$',  # kidney model is non-commercial; the liver's vessels come whole from BodyParts3D
    r'^Cochlea', r'^Cochlear nerve', r'^Vestibule', r'^Vestibular nerve', r'^Tympanic membrane', r'^Malleus', r'^Incus', r'^Stapes', r'^Auditory tube',   # non-commercial
    r'fasciculus', r'tract$', r'^Nucleus', r'[Nn]ucleus of (oculomotor|facial|vagus)', r'cochlear nucleus', r'salivatory nucleus', r'[Vv]estibular nuclei', r'^Intermedio', r'intermediate substance', r'reticular process',  # tracts and nuclei inside the cord and stem
    r'segment of eyeball', r'^Vestibular nuclei', r'^Sinus of', r'cells of ethmoid',          # the eye by its parts; hollows inside bone
])) 
KEEP = re.compile(r'^Optic tract|Tensor fasciae|Iliotibial')

ORGANS = [  # name, group: the first that matches
    (r'nodes?$|^node of|spleen|tonsil|thymus', 'lymphatic'), (r'ventricle|atrium|leaflet|cusp|papillary', 'heart'),
    (r'sclera|cornea|iris$|lens$|retina|vitreous|anterior chamber|choroid$|corona ciliaris|lacrimal|eyeball|tarsal plate', 'senses'),
    (r'thyroid gland|parathyroid|pituitary|pineal|adrenal', 'endocrine'), (r'kidney|ureter$|urinary bladder|urethra', 'urinary'),
    (r'testis|epididymis|deferent|seminal|prostate|penis|ejaculatory', 'reproductive'),
    (r'lung$|bronch|trachea|nasal cavity|nasopharynx|epiglott|thyroid cartilage|cricoid|arytenoid cart|corniculate|cuneiform cart|vocal lig|conus elast|quadrangular|thyrohyoid (lig|mem)|cricothyroid lig', 'respiratory'),
    (r'.', 'digestive')]
BRAIN_NOT = re.compile(r'nerve|plexus of|ganglion|ganglia|cauda|root|trunk|branch|chorda|cord|dura|canal of spinal', re.I)


def place(name, system):
    """the layer and, for organs, vessels and nerves, the group; bones and muscles are grouped by where they lie (systems.mjs)"""
    low = name.lower()
    if re.search(r'thyroid cartilage|cricoid cartilage|arytenoid cartilage|corniculate|cuneiform cartilage|vocal ligament|conus elasticus|quadrangular membrane|thyrohyoid (ligament|membrane)|cricothyroid ligament|epiglottic ligament', low): return 'organs', 'respiratory'
    if system == 'regions': return 'skin', 'skin'
    if system in ('skeletal', 'joints'): return 'skeleton', 'skull' if 'tooth' in low else None
    if system == 'muscular': return ('organs', 'senses') if low.startswith('tarsal plate') else ('muscles', None)
    if system in ('visceral', 'lymphoid') or re.search(r'ventricle$|of (left|right) atrium|atrium$|leaflet|cusp|papillary', low) and system == 'cardiovascular':
        return 'organs', next(group for pattern, group in ORGANS if re.search(pattern, low))
    if system == 'cardiovascular': return 'vessels', 'veins' if re.search(r'\bveins?\b|venous|vena cava|sinus', low) else 'arteries'
    if re.search(r'sclera|cornea|iris$|lens$|retina|vitreous|anterior chamber|lacrimal (gland|sac|canal)|nasolacrimal|ampulla|eyeball', low): return 'organs', 'senses'
    if re.search(r'spinal cord|cauda equina|spinal dura', low): return 'nerves', 'spinal'
    return 'nerves', 'nerves' if re.search(r'nerve|ganglion|ganglia|plexus of|brachial plexus|chorda tympani|sympathetic|optic|digital branches', low) else 'brain'


# ---------- fills from BodyParts3D: names, the shift, and what the shift was measured on ----------
HEAD, EYE_LEFT, EYE_RIGHT = (.09, 7.24, -8.88), (.14, 7.32, -8.80), (-.01, 7.32, -8.80)
FILLS = [
    (r'(left|right) kidney', (0, 7.48, -9.81), 'the adrenals and the renal arteries', 'organs', 'urinary'),
    (r'cavity of (left|right) (atrium|ventricle)|anterior leaflet of (mitral|tricuspid) valve|anterolateral head of lateral papillary muscle of left ventricle', (.12, 6.40, -9.70), 'the mitral and tricuspid leaflets and the septal papillary muscle', 'organs', 'heart'),
    (r'(common|left|right) hepatic duct|cystic duct', (0, 6.75, -9.87), 'the gallbladder and the liver segments IV and V', 'organs', 'digestive'),
    (r'.* tributary of (left|right) hepatic biliary tree', (0, 6.90, -9.90), 'the liver segments', 'organs', 'digestive'),
    (r'left vocal ligament|left conus elasticus|left cuneiform cartilage', (.12, 6.96, -9.15), 'the arytenoid and cricoid cartilages', 'organs', 'respiratory'),
    (r'right vocal ligament|right conus elasticus|right cuneiform cartilage', (.01, 6.96, -9.15), 'the arytenoid and cricoid cartilages', 'organs', 'respiratory'),
    (r'(hyo|thyro)-epiglottic ligament', (.06, 7.10, -9.00), 'the epiglottis, hyoid bone and thyroid cartilage', 'organs', 'respiratory'),
    (r'left vocalis', (.12, 6.96, -9.15), 'the arytenoid cartilage', 'muscles', 'neck'), (r'right vocalis', (.01, 6.96, -9.15), 'the arytenoid cartilage', 'muscles', 'neck'),
    (r'uvular muscle|(left|right) (levator|tensor) veli palatini|(left|right) pterygomandibular raphe|(left|right) salpingopharyngeus', HEAD, 'the sphenoid and temporal bones', 'muscles', 'neck'),
    (r'left (choroid|corona ciliaris)', EYE_LEFT, 'the sclera, iris and retina', 'organs', 'senses'), (r'right (choroid|corona ciliaris)', EYE_RIGHT, 'the sclera, iris and retina', 'organs', 'senses'),
    (r'(left|right) (ciliary ganglion|frontal nerve|nasociliary nerve|lacrimal nerve|supra-orbital nerve|supratrochlear nerve|infratrochlear nerve|(anterior|posterior) ethmoidal nerve|long ciliary nerve)|(superior|inferior) branch of (left|right) oculomotor nerve|short ciliary nerve', (.06, 7.31, -8.80), 'both eyeballs', 'nerves', 'nerves'),
    (r'(left|right) (insula|internal capsule)', HEAD, 'the ventricles', 'nerves', 'brain'),
    (r'mesentery of small intestine', (-.05, 6.6, -10.02), 'the jejunum and ileum', 'organs', 'digestive'),
    (r'(left|right) obturator vein', (0, 4.82, -8.50), 'the hip bones', 'vessels', 'veins'),
    (r'interventricular foramen', (.07, 7.16, -8.86), 'the third and lateral ventricles', 'nerves', 'brain'),
    (r'superficial perineal muscle', (0, 4.82, -8.50), 'the hip bones and pubococcygeus', 'muscles', 'pelvis'),
    (r'(left|right) semispinalis capitis', None, 'the occipital bone above and the thoracic vertebrae below', 'muscles', 'neck'),
]
LIVER_VESSELS = {'Left portal vein': ['FJ2404'], 'Right portal vein': ['FJ2405'], 'Middle hepatic vein': ['FJ2414'], 'Left hepatic vein': ['FJ2415'], 'Right hepatic vein': ['FJ2416'], 'Hepatic portal vein': ['FJ3082'],
                 'Left hepatic artery': ['FJ3095', 'FJ3091', 'FJ3092', 'FJ3093', 'FJ3106', 'FJ3107', 'FJ3077'], 'Right hepatic artery': ['FJ3117', 'FJ3075', 'FJ3076', 'FJ3114', 'FJ3115']}
LIVER_SHIFT = (0, 6.93, -9.90)

# ---------- pieces the atlas left behind: exact copies of BodyParts3D still at its shift, while the parts they join were moved ----------
LEFT_BEHIND = {   # name -> how far to move them to be where they were on those parts
    r'^(left|right) (posterior|lateral) crico-arytenoid$|^straight part of (left|right) cricothyroid$': (0, -.51, .67),   # from (0, 7.48, -9.81) to the cricoid's (0, 6.97, -9.14)
    r'^(left|right) lateral thyrohyoid ligament$': (0, -.57, .75),                                                              # to the median ligament's (.06, 6.91, -9.06)
    r'^(left|right) hyoglossus$': (0, -.45, -.18),                                                                              # to midway between the hyoid bone's and the tongue's
}
MESHES_TURNED = re.compile(r'^(left|right) fusiform gyrus$', re.I)   # inside out in the atlas


def fan(points, triangles):
    """boundary loops of a surface, as lists of points in order"""
    edges = numpy.sort(numpy.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]]), axis=1)
    unique, count = numpy.unique(edges, axis=0, return_counts=True); near = defaultdict(list)
    for a, b in unique[count == 1]: near[a].append(b); near[b].append(a)
    loops, seen = [], set()
    for start in near:
        if start in seen: continue
        loop, at = [start], start; seen.add(start)
        while following := next((n for n in near[at] if n not in seen), None): loop.append(following); seen.add(following); at = following
        loops.append(loop)
    return loops


def welded(points, triangles, marks, tolerance=2e-3):
    _, first, back = numpy.unique(numpy.round(points / tolerance).astype(numpy.int64), axis=0, return_index=True, return_inverse=True)
    triangles = back.reshape(-1)[triangles]; whole = (triangles[:, 0] != triangles[:, 1]) & (triangles[:, 1] != triangles[:, 2]) & (triangles[:, 0] != triangles[:, 2])
    return points[first], triangles[whole], marks[whole]


def close_hole(points, triangles, marks, loop, rings=24):
    """fills a hole with a sheet that goes on with the curve of the wall around it (its edge and the wall's slope there are kept, the least bending between)"""
    edge = numpy.array(loop); count = len(edge); middle = points[edge].mean(0)
    levels = [edge] + [len(points) + (ring - 1) * count + numpy.arange(count) for ring in range(1, rings)]; centre = len(points) + (rings - 1) * count
    added = numpy.concatenate([points[edge] + (middle - points[edge]) * ring / rings for ring in range(1, rings)] + [middle[None]]); sheet = []
    for ring in range(rings - 1):
        for k in range(count):
            a, b, c, d = levels[ring][k], levels[ring][(k + 1) % count], levels[ring + 1][k], levels[ring + 1][(k + 1) % count]; sheet += [(a, b, c), (b, d, c)]
    sheet += [(levels[-1][k], levels[-1][(k + 1) % count], centre) for k in range(count)]; sheet = numpy.array(sheet)
    beside = numpy.isin(triangles, edge).any(1); a, b = triangles[beside][:, [0, 1, 2]].ravel(), triangles[beside][:, [1, 2, 0]].ravel(); pairs = set(zip(a.tolist(), b.tolist()))
    if (int(edge[0]), int(edge[1])) in pairs: sheet = sheet[:, ::-1]   # wound the way of the wall
    everything, all_points = numpy.concatenate([triangles, sheet]), numpy.concatenate([points, added]); total = len(all_points)
    rows, columns = everything[:, [0, 1, 2, 1, 2, 0]].ravel(), everything[:, [1, 2, 0, 0, 1, 2]].ravel()
    link = sparse.csr_matrix((numpy.ones(len(rows)), (rows, columns)), (total, total)); link.data[:] = 1
    flat = sparse.identity(total) - sparse.diags(1 / numpy.maximum(link.sum(1).A1, 1)) @ link; bend = (flat.T @ flat).tocsr(); free = numpy.arange(len(points), total); held = numpy.arange(len(points))
    for axis in range(3): all_points[free, axis] = spsolve(bend[free][:, free].tocsc(), -bend[free][:, held] @ all_points[held, axis])
    return all_points, everything, numpy.concatenate([marks, numpy.zeros(len(sheet), marks.dtype)])


def rounded(points, triangles, marks, longest):
    """Cuts each triangle in four, over and over, until the usual side is no longer than `longest` cm. The new points lie on
    the curve the surface's own slope describes (PN triangles), so a coarsely drawn bone gets a round outline, and every
    point the atlas has stays where it is."""
    for _ in range(3):
        a, b, c = points[triangles].transpose(1, 0, 2)
        if len(triangles) > 60000 or numpy.median(numpy.linalg.norm(b - a, axis=1)) <= longest: break
        cross = numpy.cross(b - a, c - a); normal = numpy.zeros_like(points)
        for k in range(3): numpy.add.at(normal, triangles[:, k], cross)
        normal /= numpy.maximum(numpy.linalg.norm(normal, axis=1), 1e-12)[:, None]; sides = numpy.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]])
        edges, back = numpy.unique(numpy.sort(sides, axis=1), axis=0, return_inverse=True); back = back.reshape(-1); p, q = points[edges[:, 0]], points[edges[:, 1]]; n, m = normal[edges[:, 0]], normal[edges[:, 1]]; way = q - p
        lift = -(numpy.einsum('ij,ij->i', way, n)[:, None] * n - numpy.einsum('ij,ij->i', way, m)[:, None] * m) / 8
        size, most = numpy.linalg.norm(lift, axis=1), .12 * numpy.linalg.norm(way, axis=1); lift *= numpy.minimum(1, most / numpy.maximum(size, 1e-12))[:, None]; lift[numpy.einsum('ij,ij->i', n, m) < .2] = 0   # not across a sharp edge
        middle = len(points) + back.reshape(3, -1); points = numpy.concatenate([points, (p + q) / 2 + lift]); x, y, z = triangles.T; u, v, w = middle
        triangles = numpy.concatenate([numpy.stack(t, 1) for t in ((x, u, w), (u, y, v), (w, v, z), (u, v, w))]); marks = numpy.tile(marks, 4)
    return points, triangles, marks


def part_of(points, triangles, marks, chosen):
    """the triangles chosen, with only their points"""
    used, back = numpy.unique(triangles[chosen], return_inverse=True); return points[used], back.reshape(-1, 3), marks[chosen]


def tone(entry, slots):
    """0 the structure's own colour; 1 tendon on a muscle, joint cartilage on a bone"""
    pale = [bool(re.search(r'^(Tendon|Cartilage|Ligament)$', name or '')) for name in entry['materials']] or [False]
    return numpy.array(pale + [False] * 64)[numpy.minimum(slots, 63)].astype(numpy.int64)


def joined_skin(regions):
    """The atlas draws the skin as some 250 regions. Joined here, with the hair apart: neighbours share their border points
    to within .02 mm, and those are made one, so that no crack or edge of light runs along a border.
    Most regions are 3 mm thick: an outer wall, its copy as the lining (the second half of the points, or the first), and a
    rim between them. The lining is told by which half it is, since in the buttocks, thighs, ankles and forearms the atlas
    has part of it in the outer wall's colour; left in, it lay inside the body as a second skin."""
    pieces = defaultdict(list)
    for entry, points, triangles, slots in regions:
        materials = numpy.array([(name or '') for name in entry['materials']] + [''] * 64); drawn = materials[numpy.minimum(slots, 63)]; low = points[triangles].mean(1)[:, 1] < 110
        lining, second = drawn == 'Skin-in', (triangles >= len(points) // 2).sum(1); outer = drawn != 'Black'
        if lining.any():
            walls = [(lining & (second == corners)).sum() for corners in (0, 3)]
            if len(points) % 2 or min(walls): raise ValueError(f"{entry['name']}: its lining is not one half of it")
            outer &= second == (0 if walls[1] else 3)
        for kind, chosen in (('Pubic hair', (drawn == 'Black') & low), ('Hair', (drawn == 'Black') & ~low), ('Skin', outer)):
            if chosen.any(): pieces[kind].append(part_of(points, triangles, numpy.zeros(len(triangles), numpy.int64), chosen))
    joined = {}
    for kind, parts in pieces.items():
        start = numpy.cumsum([0] + [len(points) for points, _, _ in parts])
        mesh = numpy.concatenate([part[0] for part in parts]), numpy.concatenate([part[1] + first for part, first in zip(parts, start)]), numpy.concatenate([part[2] for part in parts])
        joined[kind] = welded(*mesh) if kind == 'Skin' else mesh
    return joined


def main(folder):
    atlas, bodyparts = Store(f'{folder}/atlas'), Store(f'{folder}/bodyparts3d'); body, notes = {}, []
    def add(name, layer, group, source, points, triangles, marks):
        if name in body:   # two pieces of one structure (the atlas numbers them)
            old = body[name]; body[name] = (old[0], numpy.concatenate([old[1], points]), numpy.concatenate([old[2], triangles + len(old[1])]), numpy.concatenate([old[3], marks])); return
        body[name] = ({'name': name, 'layer': layer, 'group': group, 'source': source}, points, triangles, marks)
    sided = lambda raw: raw[-2:] in ('.l', '.r')
    raws = {entry['name'] for entry in atlas.index}
    def full_name(entry):   # one of a pair left without its side
        raw = entry['name']; middle = entry['min'][0] + entry['max'][0]
        return f"{raw}.{'l' if middle > 0 else 'r'}" if not sided(raw) and abs(middle) > .5 and (f'{raw}.l' in raws) != (f'{raw}.r' in raws) else raw
    skin = []
    for entry in atlas.index:
        raw = entry['name']
        if entry['system'] == 'insertions' or (LEFT_OUT.search(raw) and not KEEP.search(raw)): continue
        points, triangles, slots = atlas.mesh(entry)
        if entry['system'] == 'regions': skin.append((entry, points, triangles, slots)); continue
        raw = full_name(entry); name = site_name(raw, sided(raw)); layer, group = place(name, entry['system'])
        plain = layer in ('organs', 'vessels', 'nerves')
        points, triangles, marks = welded(points, triangles, numpy.zeros(len(triangles), numpy.int64) if plain else tone(entry, slots))
        if name.lower().endswith('stria terminalis'): points, triangles, marks = part_of(points, triangles, marks, (points[triangles].mean(1)[:, 0] > 0) == name.startswith('Left'))   # the atlas has the pair in each
        if MESHES_TURNED.search(name): triangles = triangles[:, ::-1]; notes.append(f'{name}: turned right side out')
        for pattern, move in LEFT_BEHIND.items():
            if re.search(pattern, name, re.I): points = points + move; notes.append(f'{name}: moved {numpy.linalg.norm(move):.2f} cm to its cartilage or bone')
        add(name, layer, group, 'Z-Anatomy', points, triangles, marks)

    # ----- fills -----
    for entry in bodyparts.index:
        low = entry['name'].lower()
        for pattern, shift, measured, layer, group in FILLS:
            if not re.fullmatch(pattern, low): continue
            points, triangles, _ = bodyparts.mesh(entry)
            if shift is None:   # the skull and the thoracic spine moved differently: the shift passes evenly from one to the other
                high = numpy.clip((points[:, 1] - points[:, 1].min()) / numpy.ptp(points[:, 1]), 0, 1)[:, None]; side = 1 if 'left' in low else -1
                shift = numpy.array([.2 * side, 7.75, -10.]) * (1 - high) + numpy.array([.04, 7.18, -8.62]) * high
            add(entry['name'], layer, group, 'BodyParts3D', *welded(points + shift, triangles, numpy.zeros(len(triangles), numpy.int64))); break
    for name, files in LIVER_VESSELS.items():
        for entry in bodyparts.index:
            if entry['id'] in files:
                points, triangles, _ = bodyparts.mesh(entry); add(name, 'vessels', 'arteries' if 'artery' in name else 'veins', 'BodyParts3D', *welded(points + LIVER_SHIFT, triangles, numpy.zeros(len(triangles), numpy.int64)))

    # ----- names and divisions the atlas has wrong or does not make -----
    def divide(name, parts):
        """parts: [(new name, a test of each triangle's middle)], the first that holds; what is left keeps the old name"""
        fields, points, triangles, marks = body.pop(name); middle = points[triangles].mean(1); left = numpy.ones(len(triangles), bool)
        for new, test in [*parts, (name, lambda m: numpy.ones(len(m), bool))]:
            chosen = left & test(middle)
            if chosen.any(): body[new] = ({**fields, 'name': new}, *part_of(points, triangles, marks, chosen)); left &= ~chosen
    body['Rectum'] = ({**body['Sigmoid colon'][0], 'name': 'Rectum'}, *body.pop('Sigmoid colon')[1:]); notes.append('Rectum: the atlas calls it the sigmoid colon')
    divide('Descending colon', [('Sigmoid colon', lambda m: (m[:, 1] < 97.5) & (m[:, 0] < 9.2))]); notes.append('Sigmoid colon: divided from the descending colon at the pelvic brim')
    divide('Ascending colon', [('Caecum', lambda m: m[:, 1] < 96)])
    # the atlas runs the right vagus on into the plexus round the oesophagus and the trunk in front of the stomach, which both nerves make, the left one mostly
    divide('Right vagus nerve', [('Oesophageal plexus and vagal trunk', lambda m: m[:, 1] < 134)]); notes.append('Oesophageal plexus and vagal trunk: divided from the right vagus nerve')
    # the gums, one piece in the atlas: to each jaw what lies nearest its own teeth
    teeth = [(name, body[name][1]) for name in body if name.endswith('tooth')]; near_teeth, lower = cKDTree(numpy.concatenate([p for _, p in teeth])), numpy.concatenate([numpy.full(len(p), ' lower ' in name) for name, p in teeth])
    divide('Gingiva', [('Gingiva of lower jaw', lambda m: lower[near_teeth.query(m, k=9)[1]].mean(1) > .5), ('Gingiva of upper jaw', lambda m: numpy.ones(len(m), bool))])
    small = []
    for entry in bodyparts.index:
        if m := re.fullmatch(r'(Proximal|Middle|Distal) part of (jejunum|ileum)|Ileocecal junction', entry['name']): small.append((entry['name'].replace('Ileocecal', 'Ileocaecal'), bodyparts.mesh(entry)[0] + (-.05, 6.6, -10.02)))
    tree, whose = cKDTree(numpy.concatenate([p for _, p in small])), numpy.concatenate([numpy.full(len(p), k) for k, (_, p) in enumerate(small)])
    fields, points, triangles, marks = body.pop('Jejunum and ileum')
    votes = whose[tree.query(points[triangles].mean(1), k=15)[1]]; votes = numpy.array([numpy.bincount(row, minlength=len(small)).argmax() for row in votes])
    for name in dict.fromkeys(name for name, _ in small):   # a stretch may come in several files
        chosen = numpy.isin(votes, [k for k, (other, _) in enumerate(small) if other == name])
        if chosen.any(): body[name] = ({**fields, 'name': name}, *part_of(points, triangles, marks, chosen))
    for side in ('left', 'right'):
        name = f'{side.capitalize()} rectus femoris'; patella = body[f'{side.capitalize()} patella'][1]; fields, points, triangles, marks = body[name]
        below = points[triangles].mean(1)[:, 1] < patella[:, 1].min() + .6; body[name] = (fields, *part_of(points, triangles, marks, ~below))
        body[f'{side.capitalize()} patellar ligament'] = ({'name': f'{side.capitalize()} patellar ligament', 'layer': 'skeleton', 'group': 'leg', 'source': 'Z-Anatomy'}, *part_of(points, triangles, numpy.zeros_like(marks), below))
        for bone, title, near in (('femur', 'articular cartilage of femur at knee', lambda y: y < 60), ('tibia', 'articular cartilage of tibia', lambda y: y > 30), ('patella', 'articular cartilage of patella', lambda y: y > 0)):   # the knee's cartilage, which the site names
            fields, points, triangles, marks = body[f'{side.capitalize()} {bone}']; coated = (marks == 1) & near(points[triangles].mean(1)[:, 1])
            if coated.any():
                body[f'{side.capitalize()} {bone}'] = (fields, *part_of(points, triangles, marks, ~coated)); title = f'{side.capitalize()} {title}'
                body[title] = ({**fields, 'name': title, 'group': 'leg'}, *part_of(points, triangles, numpy.zeros_like(marks), coated))
    # the stomach has a window cut in its front, to show the lining: closed
    fields, points, triangles, marks = body['Stomach']
    for loop in fan(points, triangles):
        around = numpy.linalg.norm(numpy.diff(points[loop + loop[:1]], axis=0), axis=1).sum()
        notes.append(f'Stomach: opening {around:.1f} cm round at {points[loop].mean(0).round(1)}, {"closed" if around > 9 else "left"}')
        if around > 9: points, triangles, marks = close_hole(points, triangles, marks, loop)
    body['Stomach'] = (fields, points, triangles, marks)

    for kind, mesh in joined_skin(skin).items(): add(kind, 'skin', 'skin', 'Z-Anatomy', *mesh)

    # ----- soft parts that run through bone are pressed out of it -----
    twins = [f'{side} lateral temporomandibular ligament' for side in ('Left', 'Right')]   # each named for the other side in the atlas
    body[twins[0]], body[twins[1]] = [({**body[twins[k]][0]}, *body[twins[1 - k]][1:]) for k in (0, 1)]
    body['Inferolateral branch of right coronary artery'] = ({**body['Right inferolateral branch of right coronary artery'][0], 'name': 'Inferolateral branch of right coronary artery'}, *body.pop('Right inferolateral branch of right coronary artery')[1:])
    for side in ('Left', 'Right'):   # the atlas calls it the quadrangular membrane, which lies inside the larynx; this one hangs the larynx from the hyoid
        body[f'{side} thyrohyoid membrane'] = ({**body[f'{side} quadrangular membrane'][0], 'name': f'{side} thyrohyoid membrane'}, *body.pop(f'{side} quadrangular membrane')[1:])
    body = press_out(body, notes)
    # not the skin: it is fine already, and rounding deepens its creases
    fine = {'skeleton': .22, 'muscles': .3, 'organs': .2, 'skin': .4}
    body = {name: (fields, *rounded(*mesh, fine[fields['layer']])) if fields['layer'] in fine and fields['source'] == 'Z-Anatomy' and name != 'Skin' else (fields, *mesh) for name, (fields, *mesh) in body.items()}
    write(f'{folder}/male', list(body.values()))
    for note in notes: print(note)
    count = defaultdict(int)
    for fields, _, triangles, _ in body.values(): count[fields['layer']] += len(triangles)
    print(len(body), 'structures', dict(count))


if __name__ == '__main__': main(sys.argv[1])
