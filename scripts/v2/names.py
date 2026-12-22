# The atlas's names, turned into the site's: "Femur.l" -> "Left femur", "Vertebra T4" -> "Fourth thoracic vertebra",
# "Long head of biceps brachii.r" -> "Long head of right biceps brachii". The site's text finds structures by these names.
import re

ORDINALS = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth']
FINGERS = dict(first='thumb', second='index finger', third='middle finger', fourth='ring finger', fifth='little finger')
TOES = dict(first='big toe', second='second toe', third='third toe', fourth='fourth toe', fifth='little toe')
SPINE = dict(C='cervical', T='thoracic', L='lumbar')
SEGMENTS_OF_LIVER = {'I': 'Caudate lobe of liver', **{number: f'Hepatovenous segment {number}' for number in ['II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII']}}

# muscles the site names with the word "muscle"
KEEPS_MUSCLE = re.compile(r'^(infraspinatus|frontalis|occipitalis|temporoparietalis|procerus|nasalis|zygomaticus \w+|risorius|orbicularis oris|mentalis|temporalis)( muscle)$|pterygoid muscle$|intercostal|intertransvers|interossei|lumbrical|interspinales')

EXACT = {
    'atlas (c1)': 'atlas', 'axis (c2)': 'axis', 'manubrium of sternum': 'manubrium', 'ethmoid bone': 'ethmoid', 'nasal septal cartilage': 'septal nasal cartilage',
    'inferior nasal concha bone': 'inferior nasal concha', 'lateral process of nasal septal cartilage': 'lateral nasal cartilage',
    'coracohumeral ligament': 'coracohumeral ligament', 'frenula capsulae': 'frenula of capsule of hip joint',
    'interosseous membrane of forearm': 'interosseous membrane of {side}forearm', 'interosseous membrane of leg': 'interosseous membrane of {side}leg',
    'bucinator': 'buccinator', 'spinalis colli muscle': 'spinalis cervicis',
    'obliquus inferior capitis muscle': 'obliquus capitis inferior', 'obliquus superior capitis muscle': 'obliquus capitis superior',
    'rectus anterior capitis muscle': 'rectus capitis anterior', 'rectus lateralis capitis muscle': 'rectus capitis lateralis',
    'rectus posterior major capitis muscle': 'rectus capitis posterior major', 'rectus posterior minor capitis muscle': 'rectus capitis posterior minor',
    'inferior gemellus muscle': 'gemellus inferior', 'superior gemellus muscle': 'gemellus superior',
    'external abdominal oblique muscle': 'external oblique', 'internal abdominal oblique muscle': 'internal oblique',
    'quadratus plantae muscle': 'flexor accessorius', 'pubo-analis muscle': 'puborectalis',
    'external part of thyro-arytenoid muscle': 'thyro-arytenoid', 'thyro-epiglottic part of thyro-arytenoid muscle': 'thyro-epiglotticus', 'ary-epiglottic part of oblique arytenoid muscle': 'aryepiglotticus',
    'transverse arytenoid muscle': 'transverse arytenoid', 'scapular spinal part of deltoid muscle': 'spinal part of {side}deltoid',
    'clavicular head of pectoralis major muscle': 'clavicular part of {side}pectoralis major', 'sternocostal head of pectoralis major muscle': 'sternocostal part of {side}pectoralis major',
    'superficial head of pronator teres': 'humeral head of {side}pronator teres', 'deep head of pronator teres': 'ulnar head of {side}pronator teres',
    'intermediate tendon of digastric muscle': 'intermediate tendon of {side}digastric',
    'flexor retinaculum of wrist': 'flexor retinaculum of {side}wrist', 'extensor retinaculum of wrist': 'extensor retinaculum of {side}wrist',
    'dorsal interossei muscles of hand': 'dorsal interossei of {side}hand', 'palmar interossei muscles': 'palmar interossei of {side}hand', 'lumbrical muscles of hand': 'lumbricals of {side}hand',
    'dorsal interossei muscles of foot': 'dorsal interossei of {side}foot', 'plantar interossei muscles': 'plantar interossei of {side}foot', 'lumbrical muscles of foot': 'lumbricals of {side}foot',
    'sesamoid bones of foot': 'sesamoid bones of {side}foot', 'navicular bone': 'navicular bone of {side}foot',
    'superior tarsus': 'tarsal plate of {side}upper eyelid', 'inferior tarsus': 'tarsal plate of {side}lower eyelid',
    'suprarenal gland': 'adrenal gland', 'seminal gland': 'seminal vesicle', 'ductus deferens': 'deferent duct', 'vermiform appendix': 'appendix', 'meso-appendix': 'mesoappendix',
    'adenohypophysis': 'anterior lobe of pituitary gland', 'neurohypophysis': 'posterior lobe of pituitary gland', 'pineal gland': 'pineal body',
    'free taenia': 'taenia libera', 'mesocolic taenia': 'taenia mesocolica', 'omental taenia': 'taenia omentalis',
    'pleura': 'pleura', 'accessory pancreatic duct': 'pancreatic duct, accessory', 'bile duct': 'common bile duct',
    'superior lobe of left lung': 'superior lobe of left lung', 'aortic arch': 'arch of aorta', 'thoracic aorta': 'descending thoracic aorta',
    'inferior vena cava (abdominal part)': 'abdominal part of inferior vena cava', 'inferior vena cava (thoracic part)': 'thoracic part of inferior vena cava',
    'proper hepatic artery': 'hepatic artery proper', 'left coronary artery': 'trunk of left coronary artery', 'circumflex artery of heart': 'circumflex branch of left coronary artery',
    'anterior interventricular artery': 'anterior interventricular branch of left coronary artery', 'septal branches of anterior interventricular artery': 'septal branches of anterior interventricular branch',
    'marginal artery': 'marginal artery of colon', "inferior vein of left ventricle (//posterior '')": 'posterior vein of left ventricle',
    'left ventricle': 'wall of left ventricle', 'right ventricle': 'wall of right ventricle', 'left atrium': 'wall of left atrium', 'right atrium': 'wall of right atrium',
    'anterior semilunar leaflet of pulmonary valve': 'anterior cusp of pulmonary valve', 'left semilunar leaflet of pulmonary valve': 'left cusp of pulmonary valve', 'right semilunar leaflet of pulmonary valve': 'right cusp of pulmonary valve',
    'left coronary leaflet': 'left coronary cusp of aortic valve', 'right coronary leaflet': 'right coronary cusp of aortic valve', 'non-coronary leaflet': 'non-coronary cusp of aortic valve',
    'septal leaflet of right atrioventricular valve': 'septal leaflet of tricuspid valve', 'inferior leaflet of right atrioventricular valve': 'inferior leaflet of tricuspid valve', 'posterior leaflet of left atrioventricular valve': 'posterior leaflet of mitral valve',
    'superficial palmar arch': 'superficial palmar arterial arch', 'deep venous palmar arch': 'deep palmar venous arch', 'superficial venous palmar arch': 'superficial palmar venous arch',
    'anterior chamber of eyeball': 'anterior chamber of {side}eyeball', 'zonular fibres': 'suspensory ligament of {side}lens', 'suspensory ligament of eyeball': 'suspensory ligament of {side}eyeball',
    'opercular part of inferior frontal gyrus': 'opercular part of {side}inferior frontal gyrus', 'triangular part of inferior frontal gyrus': 'triangular part of {side}inferior frontal gyrus', 'orbital part of inferior frontal gyrus': 'orbital part of {side}inferior frontal gyrus',
    'superior temporal gyrus (lateral part)': 'superior temporal gyrus', 'temporal plane': 'planum temporale', 'straight gyrus (gyrus rectus)': 'gyrus rectus',
    'medial occipitotemporal gyrus (parahippocampal*)': 'parahippocampal gyrus', 'lateral occipitotemporal gyrus': 'fusiform gyrus', 'lateral occipital gyrus (middle occipital gyrus*)': 'middle occipital gyrus',
    'inferior occipital gyrus and sulcus*': 'inferior occipital gyrus', 'superior occipital gyri': 'superior occipital gyrus', 'paracentral gyrus and sulcus*': 'paracentral lobule',
    'orbital gyri (frontomarginal gyrus and sulcus*)': 'frontomarginal gyrus', 'transverse frontopolar gyrus and sulcus*': 'transverse gyrus of {side}frontal pole',
    'insula (subcentral gyrus and ant. and post. sulci*)': 'subcentral gyrus',
    'cingulate gyrus (posteroventral part*)': 'posteroventral part of {side}cingulate gyrus', 'cingulate gyrus and sulcus (middle anterior part)': 'middle anterior part of {side}cingulate gyrus',
    'cingulate gyrus and sulcus (middle posterior part)': 'middle posterior part of {side}cingulate gyrus', 'cingulate gyrus and sulcus (posterior dorsal part)': 'posterodorsal part of {side}cingulate gyrus', 'cingulate sulcus (marginal part*)': 'marginal branch of {side}cingulate sulcus',
    'occipitotemporal sulcus (lateral part*)': 'occipitotemporal sulcus', 'orbital sulci (h-shaped orbital sulci*)': 'orbital sulci', 'orbital sulci (lateral orbital sulcus*)': 'lateral orbital sulcus',
    'precentral sulcus (superior part)*': 'superior precentral sulcus', 'precentral sulcus (inferior part)*': 'inferior precentral sulcus', 'anterior occipital sulcus*': 'anterior occipital sulcus',
    'lat_fis-ant-horizont': 'anterior ramus of {side}lateral sulcus', 'lat_fis-ant-vertical': 'ascending ramus of {side}lateral sulcus', 'lat_fis-post': 'posterior ramus of {side}lateral sulcus', 'sulcus interm_prim-jensen': 'intermediate sulcus of Jensen, {side}parietal lobe',
    'amygdaloid body': 'amygdala', 'mamillary body': 'mammillary body', 'aqueduct of midbrain': 'cerebral aqueduct', 'base of peduncle': 'cerebral peduncle',
    'white matter of telencephalon': 'cerebral white matter', "central canal'": 'central canal of spinal cord', 'central canal': 'central canal of spinal cord', 'spinal dura': 'spinal dura mater',
    'subclavian nerve': 'subclavian nerve', 'ganglia of sympathetic trunk': 'ganglia of {side}sympathetic trunk',
    'interpubic disc': 'interpubic disc', 'inferior lateral brachial cutaneous nerve': 'inferior lateral brachial cutaneous nerve', 'superior anorectal artery': 'superior rectal artery',
    'mucosa of nasal cavity': 'mucosa of nasal cavity', 'posterior lateral nasal branches of sphenopalatine artery.': 'posterior lateral nasal branches of sphenopalatine artery',
    'insular branches of middle cerebral artery (m2-segment)': 'insular branches of {side}middle cerebral artery', 'insular branches of middle cerebral artery (m2)': 'insular branches of {side}middle cerebral artery',
    'middle cerebral artery (m1-segment)': 'sphenoid part of {side}middle cerebral artery', 'middle cerebral artery (m3 segment)': 'opercular part of {side}middle cerebral artery', 'middle cerebral artery (m3-segment)': 'opercular part of {side}middle cerebral artery',
    'temporal branches of middle cerebral artery': 'temporal branches of {side}middle cerebral artery', 'parietal branches of middle cerebral artery': 'parietal branches of {side}middle cerebral artery',
    'branch to angular gyrus': 'artery of {side}angular gyrus', 'superficial branch of medial plantar artery': 'superficial medial plantar artery', 'jejunum': 'jejunum and ileum',
    'opponens digiti minimi muscle of foot': 'opponens digiti minimi of {side}foot', 'opponens digiti minimi muscle of hand': 'opponens digiti minimi of {side}hand', 'flexor digiti minimi of hand': 'flexor digiti minimi brevis of {side}hand', 'flexor digiti minimi of foot': 'flexor digiti minimi brevis of {side}foot',
    'abductor digiti minimi of hand': 'abductor digiti minimi of {side}hand', 'abductor digiti minimi of foot': 'abductor digiti minimi of {side}foot',
    'middle colic artery': 'middle colic artery',
}
CEREBELLUM = re.compile(r'^(anterior quadrangular lobule|posterior quadrangular lobule|biventral lobule|central lobule|wing of central lobule|gracile lobule|inferior semilunar lobule|superior semilunar lobule|culmen|declive|flocculus|folium of vermis|nodule of vermis|pyramis of vermis|tuber of vermis|uvula of vermis)$')
IN_TWO = re.compile(r'^((?:long|short|medial|lateral|oblique|transverse|superficial|deep|humeral|ulnar|humero-ulnar|radial|acromial|clavicular|spinal|ascending|descending|abdominal|sternocostal|orbital|palpebral|straight|superior|inferior|anterior|posterior) (?:head|part|belly) of )(.+)$')


def site_name(raw, sided):
    name = re.sub(r'\.(l|r)$', '', raw); side = {'l': 'left ', 'r': 'right '}[raw[-1]] if name != raw else ''
    name = re.sub(r'\s+', ' ', name).strip().lower()
    if name.startswith('(') and name.endswith(')'): name = name[1:-1]
    name = re.sub(r'^\((.*?)\)', r'\1', name)
    if name in EXACT:
        name = EXACT[name]
        if '{side}' in name: name, side = name.replace('{side}', side), ''
    elif m := re.match(r'vertebra ([ctl])(\d+)$', name): name = f'{ORDINALS[int(m[2]) - 1]} {SPINE[m[1].upper()]} vertebra'
    elif m := re.match(r'(intervertebral disc|nucleus pulposus) (.*)$', name): name = f'{m[1]} {m[2].upper()}'
    elif m := re.match(r'(proximal|middle|distal) phalanx of (\w+) finger of (hand|foot)$', name): name, side = f'{m[1]} phalanx of {side}{(FINGERS if m[3] == "hand" else TOES)[m[2]]}', ''
    elif m := re.match(r'costal cartilage of (\w+) rib$', name): name = f'{m[1]} costal cartilage'
    elif m := re.match(r'(upper|lower) (?:(first|second) )?(medial incisor|lateral incisor|canine|premolar|molar)', name):
        kind = {'medial incisor': 'central secondary incisor', 'lateral incisor': 'lateral secondary incisor', 'canine': 'secondary canine', 'premolar': 'secondary premolar', 'molar': 'secondary molar'}[m[3]]
        name = f'{m[1]} {m[2] + " " if m[2] else ""}{kind} tooth'
    elif m := re.search(r'segment of liver \((\w+)\)$', name): name = SEGMENTS_OF_LIVER[m[1].upper()]
    elif CEREBELLUM.match(name): name = name.replace(' of vermis', '') + (' of vermis of cerebellum' if not sided else ' of cerebellum')
    elif re.match(r'(scaphoid|lunate|pisiform|trapezium|trapezoid|capitate|hamate) bone$', name): name = name[:-5]
    elif name == 'triquetrum bone': name = 'triquetral'
    else:
        name = re.sub(r' \((I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII|B[IVX+B]*)\)$', '', name, flags=re.I).replace('*', '')
        if re.search(r'\bmuscles?\b', name) and not KEEPS_MUSCLE.search(name): name = re.sub(r'(?<!to ) muscles?$', '', name) if not re.match(r'nerve to', name) else name
        name = name.replace(' colli', ' cervicis') if re.match(r'(iliocostalis|longissimus|semispinalis|splenius)', name) else name
        if side and (m := IN_TWO.match(name)) and not re.search(r'nerve|plexus|ligament', name): name, side = f'{m[1]}{side}{m[2]}', ''
    if side and re.match(r'(left|right) ', name): side = ''
    name = side + name
    return name[0].upper() + name[1:]
