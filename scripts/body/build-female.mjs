// Builds the female body.
// No free model of a whole female body exists whose skin, bones, muscles and organs belong together, so hers is the
// male body (data/male/, built first by build-male.mjs: one man, whose parts all fit each other) carried onto a slim
// young woman's skin: the MakeHuman base mesh (CC0) with its young-female and low-weight shapes. The MakeHuman mesh is
// laid onto his skin vertex by vertex, the same mesh in its female shape is her skin, and one smooth deformation takes
// each spot on his skin to the same spot on hers; everything inside follows (transfer.mjs). The pose does not change
// and nothing is cut, so what fitted in him fits in her.
// What is hers alone is scanned: her uterus, vagina, ovaries, tubes and their ligaments, and her breasts, from the NIH
// Visible Human Female (Human Reference Atlas, CC BY 4.0), fitted into her pelvis and under her skin. His own
// reproductive organs are left out.
// She is dressed in MakeHuman's own clothing (CC0): a sports top and shorts, from `MakeHuman clothes (CC0)/clothes`
// in the models folder (the makehuman_system_assets_cc0 pack of files.makehumancommunity.org).
// Usage: node scripts/body/build-female.mjs <"Human Anatomy 3D Models" folder> <female-reproductive-3d-models folder>
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { writeStore, readPoints } from '../v2/store.mjs';
import { readParts, readLayer, builtFolder, V2 } from './built.mjs';
import { transfer, keepUnder } from './transfer.mjs';
import { readOrgan, FRAMES } from './hra.mjs';
import { register, warpMesh, startMap } from './register.mjs';
import { pushOutOf, obstacleOf, centreOf, InsideTest } from './clearance.mjs';
import { Assembly } from './assemble.mjs';
import { readGarment, wear, writeClothing } from './garments.mjs';
import { bounds, refine, soften } from './mesh.mjs';
import { PointGrid } from './fit.mjs';
import { LAYERS } from './systems.mjs';
import { readDetail, detailParts, meetOpening, joinToBladder, vulvaSkin, seat, layoutForward, pressTogether, tuckUnder, hangUnderArch, partCentre } from './pelvic-detail.mjs';
import { breastSurface, breastFat } from './breast-surface.mjs';

const [root, reproductive] = process.argv.slice(2);
if (!root || !reproductive) throw new Error('usage: node scripts/body/build-female.mjs <"Human Anatomy 3D Models" folder> <female-reproductive-3d-models folder>');
const HEIGHT = 163;   // cm
/* the MakeHuman shape nearest the man, and hers: its young Caucasian female shape plus half its lowest-weight one */
const HIS_SHAPE = { 'caucasian-male-young': 1 };
/* MakeHuman's woman has small hands and feet, and in his pose they came out at 8.6% and 11.9% of her height (a hand of
   14 cm and a foot of 19): a woman's are about 10.7% and 14.7% (Gordon 1989, ANSUR). Each is drawn this much larger. */
const HANDS_AND_FEET = { hand: 1.22, foot: 1.22 };
/* v2: enlarged evenly, MakeHuman's foot stood her ankle 10 cm off the floor, where 7 is usual, and its woman's shin is seven
   tenths of her thigh, where eight is. Both brought to the shares of his height they are in him. */
const LENGTHS = V2 ? { shin: 1.15, foot: 0.73 } : {};
/* v2: the size of the bones of her hands and feet to his: a woman's of her height are about 17.8 and 24 cm long, and his are 17.7 and 25.5, with a little more flesh round hers */
const BONES = V2 ? { hand: 1, foot: 0.97 } : null;
const HER_SHAPE = { 'caucasian-female-young': 1, 'universal-female-young-averagemuscle-minweight': 0.5 };

/* ---------- His body, without what is his alone ---------- */
/* his outer ear is a part of its own; her skin has ears */
const HIS_ALONE = /penis|penile|\btest(is|es|icular)\b|scrot|prostat|seminal|vesicular|deferent|ejaculat|epididym|cremaster|^urethra$|^External ear$/i;
/* The turn, size and place that carry one set of points onto another as nearly as a rigid body can (Horn's method):
   returns the map, with its scale. `from` and `to` are matching lists of positions. size: the scale to use, where it
   is not to be taken from these points. */
function likeness(from, to, size = null) {
  const mean = lists => { const sum = [0, 0, 0]; let count = 0; for (const list of lists) for (let k = 0; k < list.length; k += 3) { sum[0] += list[k]; sum[1] += list[k + 1]; sum[2] += list[k + 2]; count++; } return sum.map(value => value / count); };
  const a = mean(from), b = mean(to), M = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  let spreadFrom = 0, spreadTo = 0;
  from.forEach((list, which) => { for (let k = 0; k < list.length; k += 3) {
    const p = [list[k] - a[0], list[k + 1] - a[1], list[k + 2] - a[2]], q = [to[which][k] - b[0], to[which][k + 1] - b[1], to[which][k + 2] - b[2]];
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) M[r][c] += p[r] * q[c];
    spreadFrom += p[0] ** 2 + p[1] ** 2 + p[2] ** 2; spreadTo += q[0] ** 2 + q[1] ** 2 + q[2] ** 2;
  } });
  const [[xx, xy, xz], [yx, yy, yz], [zx, zy, zz]] = M;
  const N = [[xx + yy + zz, yz - zy, zx - xz, xy - yx], [yz - zy, xx - yy - zz, xy + yx, zx + xz], [zx - xz, xy + yx, yy - xx - zz, yz + zy], [xy - yx, zx + xz, yz + zy, zz - xx - yy]];
  const shift = Math.max(...N.map(row => row.reduce((sum, value) => sum + Math.abs(value), 0)));   // makes the wanted eigenvalue the largest in size
  let q = [1, 0, 0, 0];
  for (let round = 0; round < 500; round++) { const next = N.map((row, r) => row.reduce((sum, value, c) => sum + value * q[c], shift * q[r])), length = Math.hypot(...next); q = next.map(value => value / length); }
  const [w, x, y, z] = q, scale = size ?? Math.min(1, Math.sqrt(spreadTo / spreadFrom));   // never larger than it was
  const R = [[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]];
  const place = (px, py, pz) => { const p = [px - a[0], py - a[1], pz - a[2]]; return R.map((row, r) => b[r] + scale * (row[0] * p[0] + row[1] * p[1] + row[2] * p[2])); };
  place.scale = scale;
  return place;
}
/* what of his hangs outside his body: his skin runs over it, and her skin has no such place */
const OUTSIDE = /penis|penile|\btest(is|es|icular)\b|scrot|epididym/i, outside = [];
const male = readParts('male');
const structures = [], gonadal = [];
let left = 0;
for (const layer of LAYERS) for (const piece of await readLayer('male', layer)) {
  const part = male.parts[piece.part];
  /* v2: the vessels of the testes are, from the aorta and the great veins to the brim of the pelvis, those of the ovaries: kept that far, and led to her ovaries once those are placed */
  if (V2 && / testicular (artery|vein)$/.test(part.name)) { gonadal.push({ positions: piece.positions, indices: piece.indices, name: part.name.replace('testicular', 'ovarian'), layer, part }); structures.push(gonadal.at(-1)); continue; }
  if (OUTSIDE.test(part.name)) outside.push(...piece.positions);
  if (HIS_ALONE.test(part.name) || (layer === 'organs' && part.group === 'reproductive') || (layer === 'skin' && part.name !== 'Skin')) { left++; continue; }
  structures.push({ ...piece, name: part.name, layer, part });
}
console.log(`female: ${structures.length} of his structures carried across, ${left} left out`);
/* v2: a flat sheet is drawn in long triangles, which would run straight where the body bends: cut short first (the
   ligaments between the spines of the vertebrae ran straight across the hollow of her back). */
if (V2) for (const structure of structures) {
  if (structure.layer === 'skin' || new Set(structure.tones).size > 1) continue;   // a tone for the whole of it, or none
  const LONGEST = 3, long = (points, u, v) => Math.hypot(points[3 * u] - points[3 * v], points[3 * u + 1] - points[3 * v + 1], points[3 * u + 2] - points[3 * v + 2]) > LONGEST;
  Object.assign(structure, refine(structure, (a, b, c, points) => long(points, a, b) || long(points, b, c) || long(points, c, a), 5));
  if (structure.tones) structure.tones = new Uint8Array(structure.positions.length / 3).fill(structure.tones[0]);
}
/* The small bowel is a long soft coil, and reshaping it with the body pulls its loops out of shape. It is shared as it
   is: his coils and their mesentery, as one piece, turned, sized and placed where the reshaping would put them. */
const SHARED = /(jejunum|ileum)$|ileoca?ecal junction|^Mesentery of small intestine$/i;
const shared = structures.filter(structure => structure.layer === 'organs' && SHARED.test(structure.name)), his = shared.map(structure => structure.positions.slice());
/* Teeth are hard, and stand in a row: reshaped with the body and pressed under the lips point by point, the front ones
   come out dented and out of line. The teeth of each jaw keep their shapes and their row, as one piece, turned, sized
   and placed with the bone they stand in. (In version 1 each tooth is turned and placed by itself, all sized alike.) */
const teeth = structures.filter(structure => structure.layer === 'skeleton' && /\btooth$/i.test(structure.name)), hisTeeth = teeth.map(structure => structure.positions.slice());
/* the bone they stand in: what of each jaw lies within a centimetre of a tooth */
const JAWS = { upper: /^(Left|Right) maxilla$/, lower: /^Mandible$/ }, sockets = {};
if (V2) for (const [jaw, pattern] of Object.entries(JAWS)) {
  const near = new PointGrid(Float32Array.from(teeth.flatMap((tooth, which) => (tooth.name.includes(` ${jaw} `) ? Array.from(hisTeeth[which]) : []))), 1);
  sockets[jaw] = structures.filter(structure => pattern.test(structure.name)).map(bone => {
    const points = []; for (let k = 0; k < bone.positions.length; k += 3) if (near.nearest(bone.positions[k], bone.positions[k + 1], bone.positions[k + 2], 1)[0] >= 0) points.push(k);
    return { bone, points, his: Float32Array.from(points.flatMap(k => Array.from(bone.positions.subarray(k, k + 3)))) };
  });
}
if (!outside.length) throw new Error('he has no penis or scrotum to tell his skin over them by');
const genitals = new PointGrid(Float32Array.from(outside), 1);
const { segment, lining, breast, rest } = transfer(structures, `${root}/MakeHuman (CC0)`, HIS_SHAPE, HER_SHAPE, { height: HEIGHT, sizes: HANDS_AND_FEET, lengths: LENGTHS, bones: BONES, apart: (x, y, z) => genitals.nearest(x, y, z, 2)[0] >= 0 });
{
  const place = likeness(his, shared.map(structure => structure.positions));
  shared.forEach((structure, which) => { for (let k = 0; k < his[which].length; k += 3) structure.positions.set(place(his[which][k], his[which][k + 1], his[which][k + 2]), k); });
  console.log(`female: his small bowel shared as it is: ${shared.length} structures, at ${place.scale.toFixed(3)} of his size`);
}
{
  if (!teeth.length) throw new Error('he has no teeth to share');
  if (!V2) {
    const { scale } = likeness(hisTeeth, teeth.map(structure => structure.positions));
    teeth.forEach((structure, which) => {
      const place = likeness([hisTeeth[which]], [structure.positions], scale);
      for (let k = 0; k < hisTeeth[which].length; k += 3) structure.positions.set(place(hisTeeth[which][k], hisTeeth[which][k + 1], hisTeeth[which][k + 2]), k);
    });
    console.log(`female: his teeth shared as they are: ${teeth.length}, each at ${scale.toFixed(3)} of his size`);
  } else for (const jaw of ['upper', 'lower']) {
    const row = teeth.map((structure, which) => which).filter(which => teeth[which].name.includes(` ${jaw} `));
    const place = likeness(sockets[jaw].map(socket => socket.his), sockets[jaw].map(({ bone, points }) => Float32Array.from(points.flatMap(k => Array.from(bone.positions.subarray(k, k + 3))))));   // where the bone round them went
    for (const which of row) for (let k = 0; k < hisTeeth[which].length; k += 3) teeth[which].positions.set(place(hisTeeth[which][k], hisTeeth[which][k + 1], hisTeeth[which][k + 2]), k);
    console.log(`female: his ${jaw} teeth shared as they are: ${row.length}, at ${place.scale.toFixed(3)} of their size`);
  }
}
const skin = structures.find(structure => structure.layer === 'skin');
const hers = name => { const found = structures.filter(structure => structure.name === name); if (!found.length) throw new Error(`she has no ${name}`); return found; };

/* ---------- Her scanned pelvic organs ---------- */
const read = async path => (await readOrgan(path, FRAMES.female)).map(mesh => ({ ...mesh, file: path.split('/').pop() }));
const pelvis = await read(`${reproductive}/HRA_bony_pelvis_female_VHF.glb`);
const bladder = await read(`${root}/Urinary/Human Reference Atlas (GLB)/HRA_urinary_bladder_female_vh.glb`);
const rectum = (await read(`${reproductive}/HRA_female_pelvic_soft_tissue_set_VHF.glb`)).filter(mesh => /F_rectum$/.test(mesh.raw));
const scanned = [];
for (const file of ['uterus', 'vagina', 'cervix', 'fallopian_tube_left', 'fallopian_tube_right', 'ovary_left', 'ovary_right', 'uterine_ovarian_ligaments_broad_round']) scanned.push(...await read(`${reproductive}/HRA_${file}_female_VHF.glb`));
/* the same organ appears in more than one file (the cervix in three): keep the first */
{
  const seen = new Set();
  for (let k = 0; k < scanned.length; k++) { const key = `${scanned[k].raw}|${scanned[k].positions.length}`; if (seen.has(key)) scanned.splice(k--, 1); else seen.add(key); }
}
/* v2: his bladder is drawn full, and in front of her uterus there is less room for it: a share smaller, from its neck */
if (V2) for (const { positions } of hers('Urinary bladder')) {
  const FULL = 0.78, low = bounds(positions).min[1], neck = [0, 0, 0]; let count = 0;
  for (let k = 0; k < positions.length; k += 3) if (positions[k + 1] < low + 0.5) { for (let c = 0; c < 3; c++) neck[c] += positions[k + c]; count++; }
  for (let k = 0; k < positions.length; k++) positions[k] = neck[k % 3] / count + FULL * (positions[k] - neck[k % 3] / count);
}
/* the scan's pelvis onto hers, bone by bone, and its bladder and rectum onto hers, so that what lay between them in
   the scan (the uterus and vagina) lies between hers */
console.log('fitting the scanned pelvis to hers:');
const bone = pattern => pelvis.filter(mesh => pattern.test(mesh.raw));
const pairs = [
  { name: 'left hip bone', source: bone(/(pubis|ilium|ischium)_compact_bone_L/), target: hers('Left hip bone') },
  { name: 'right hip bone', source: bone(/(pubis|ilium|ischium)_compact_bone_R/), target: hers('Right hip bone') },
  { name: 'sacrum', source: bone(/F_sacrum/), target: hers('Sacrum') },
  { name: 'bladder', source: bladder, target: hers('Urinary bladder') },
  { name: 'rectum', source: rectum, target: hers('Rectum') },
];
for (const pair of pairs) if (!pair.source.length) throw new Error(`nothing scanned to match for the ${pair.name}`);
const hips = meshes => centreOf(meshes);
const toHer = register({ pairs, start: startMap(1, 1, hips(bone(/(pubis|ilium|ischium)_compact/)), hips([...hers('Left hip bone'), ...hers('Right hip bone')])) });
const added = scanned.map(mesh => ({ ...warpMesh(mesh, toHer), name: mesh.name, layer: 'organs', group: 'reproductive' }));
/* the close-up pelvic model, placed by the same map; her scanned vagina, cervix and uterus then meet its opening */
const detail = readDetail(toHer);
/* v2: his perineum is longer than hers, from the root of the penis to the anus: her anal canal and what lies round it come
   forward to where a woman's is, 3 to 5 cm behind the vaginal opening, less and less with distance */
if (V2) {
  const FORWARD = 0.8, REACH = 3, ring = bounds(Float32Array.from(structures.filter(structure => /external anal sphincter$/i.test(structure.name)).flatMap(({ positions }) => Array.from(positions)))), middle = ring.min.map((value, axis) => (value + ring.max[axis]) / 2);
  for (const { layer, positions } of structures) {
    if (layer === 'skin' || layer === 'skeleton') continue;
    for (let k = 0; k < positions.length; k += 3) positions[k + 2] += FORWARD * Math.exp(-(((positions[k] - middle[0]) ** 2 + (positions[k + 1] - middle[1]) ** 2 + (positions[k + 2] - middle[2]) ** 2) / REACH ** 2));
  }
}
/* Seated in her (pelvic-detail.mjs, seat): its clitoris under her pubic symphysis, a little above the floor of her
   crotch, and the vulva lying back from there along that floor. (Seated by its anus on hers it lay a hand's breadth
   too far back: her crotch is longer from front to back than the model's.) */
{
  const lowest = meshes => meshes.flatMap(mesh => Array.from({ length: mesh.positions.length / 3 }, (_, k) => Array.from(mesh.positions.subarray(3 * k, 3 * k + 3)))).reduce((low, p) => (p[1] < low[1] ? p : low));
  const anus = lowest(structures.filter(structure => /external anal sphincter$/i.test(structure.name)));
  /* Her thighs meet under her crotch, and their skin there is no floor of it. The floor is traced along her midline
     from her crotch's height just in front of her anus (trunk skin there): the lowest of her midline skin in each
     centimetre forward, no more than a centimetre below that height (the thighs meet far lower) nor more than eight
     above (her belly), and read between those points. */
  const midline = [];
  for (let v = 0; v < segment.length; v++) { const k = 3 * v; if (Math.abs(skin.positions[k]) < 1 && skin.positions[k + 2] > anus[2] && skin.positions[k + 2] < anus[2] + 14) midline.push({ trunk: !/^thigh/.test(segment[v]), y: skin.positions[k + 1], z: skin.positions[k + 2] }); }
  const near = midline.filter(p => p.trunk && Math.abs(p.z - (anus[2] + 3)) < 1.5);
  if (!near.length) throw new Error('none of her crotch\'s own skin in front of her anus');
  const reference = Math.min(...near.map(p => p.y));
  const line = new Map();
  for (const p of midline) { if (p.y < reference - 1 || p.y > reference + 8) continue; const key = Math.round(p.z); if (!line.has(key) || p.y < line.get(key).y) line.set(key, p); }
  const points = [...line.values()].sort((a, b) => a.z - b.z);
  const floor = z => {
    const after = points.findIndex(p => p.z >= z);
    if (after <= 0) throw new Error(`her crotch's floor does not reach ${z.toFixed(1)} cm forward`);
    const a = points[after - 1], b = points[after];
    return a.y + (b.y - a.y) * (z - a.z) / (b.z - a.z || 1);
  };
  /* the clitoris lies under the back of her pubic symphysis, and the vulva runs back from it toward her anus */
  const INSIDE = 1.3;   // cm the clitoris lies above the floor: the outer lips' crests, which hang that far below it, then lie level with her skin
  const glansZ = Math.min(...hers('Pubic symphysis').map(mesh => bounds(mesh.positions).min[2]));
  const LENGTH = 4.5;   // cm from the clitoris back to the fourchette: the stretch of floor the vulva lies along
  const glans = partCentre(detail, 'glans'), forward = layoutForward(detail), behind = glans.map((value, c) => value - LENGTH * forward[c]);
  const seated = seat(detail, [[glans, [0, floor(glansZ) + INSIDE, glansZ]], [behind, [0, floor(glansZ - LENGTH) + INSIDE, glansZ - LENGTH]]]);
  /* how wide her crotch is between her thighs, along that stretch: the nearest her skin comes to her midline a centimetre or two below the floor, where her thighs wall it */
  const widths = [];
  for (let z = glansZ - LENGTH; z <= glansZ; z += 0.5) {
    let nearest = Infinity;
    for (let v = 0; v < segment.length; v++) { const k = 3 * v; if (Math.abs(skin.positions[k + 2] - z) < 0.75 && skin.positions[k + 1] > floor(z) - 2.5 && skin.positions[k + 1] < floor(z) - 0.75) nearest = Math.min(nearest, Math.abs(skin.positions[k])); }
    if (nearest < Infinity) widths.push(nearest);
  }
  if (!widths.length) throw new Error('none of her skin beside her crotch, under its floor');
  const halfWidth = widths.sort((a, b) => a - b)[widths.length >> 1];
  pressTogether(detail, halfWidth);
  console.log(`  her crotch is ${(2 * halfWidth).toFixed(1)} cm wide between her thighs: the vulva's outer lips pressed together to fit`);
  console.log(`  the crura of her clitoris let down under her pubic arch by up to ${hangUnderArch(detail, [...hers('Left hip bone'), ...hers('Right hip bone')], V2 ? { gap: 0.15, beside: 0.4 } : {}).toFixed(1)} cm`);
  console.log(`  the vulva seated on her crotch: turned ${seated.turn.toFixed(0)} degrees in her midplane, its clitoris moved ${seated.moved[0].toFixed(1)} cm, to ${(glansZ - anus[2]).toFixed(1)} cm in front of her anus`);
}
{
  const correct = meetOpening(added, detail, [...hers('Left hip bone'), ...hers('Right hip bone'), ...hers('Sacrum')]);
  for (const mesh of added) mesh.positions = warpMesh(mesh, correct).positions;
}
/* The scan's right ovary, tube and ligaments lie further from her midline than its left ones, and in her pelvis that
   put them into the bone and muscle of its wall: the wider side is drawn in to the width of the other, beyond two
   centimetres from the midline. And the scan is of a woman of 59, whose ovaries had shrunk to a third of their volume:
   each is brought to a young woman's size (about 3 cm long) about its own middle. */
{
  const KEEP = 2, YOUNG = 1.5, inPelvis = added.filter(mesh => mesh.group !== 'breast');
  const ovary = side => { const found = added.filter(mesh => mesh.name === `${side} ovary`); if (found.length !== 1) throw new Error(`expected one ${side.toLowerCase()} ovary, found ${found.length}`); return found[0]; };
  const out = { 1: centreOf([ovary('Left')])[0], [-1]: -centreOf([ovary('Right')])[0] }, wide = out[1] > out[-1] ? 1 : -1;
  if (out[-wide] <= KEEP) throw new Error('an ovary lies at her midline');
  const rate = (out[-wide] - KEEP) / (out[wide] - KEEP);
  for (const mesh of inPelvis) for (let k = 0; k < mesh.positions.length; k += 3) { const from = wide * mesh.positions[k]; if (from > KEEP) mesh.positions[k] = wide * (KEEP + (from - KEEP) * rate); }
  for (const side of ['Left', 'Right']) { const mesh = ovary(side), middle = centreOf([mesh]); for (let k = 0; k < mesh.positions.length; k++) mesh.positions[k] = middle[k % 3] + YOUNG * (mesh.positions[k] - middle[k % 3]); }
  console.log(`  her ${wide > 0 ? 'left' : 'right'} ovary, tube and ligaments drawn in from ${out[wide].toFixed(1)} to ${out[-wide].toFixed(1)} cm from her midline; her ovaries sized x${YOUNG}`);
}
/* the vessels to her ovaries: cut off just below the brim of her pelvis (the top of her sacrum) and bent, over their last ten centimetres, to end at the ovary */
for (const vessel of gonadal) {
  const ovary = centreOf(added.filter(mesh => mesh.name === `${vessel.name.split(' ')[0]} ovary`)), brim = bounds(hers('Sacrum')[0].positions).max[1] - 1.5, p = vessel.positions, kept = [];
  for (let t = 0; t < vessel.indices.length; t += 3) if ([0, 1, 2].every(c => p[3 * vessel.indices[t + c] + 1] > brim)) kept.push(vessel.indices[t], vessel.indices[t + 1], vessel.indices[t + 2]);
  const used = [...new Set(kept)], last = [0, 0, 0]; let count = 0;
  for (const v of used) if (p[3 * v + 1] < brim + 1) { for (let c = 0; c < 3; c++) last[c] += p[3 * v + c]; count++; }
  if (!count) throw new Error(`${vessel.name} does not reach the brim of her pelvis`);
  const slot = new Map(used.map((v, k) => [v, k])), positions = new Float32Array(3 * used.length);
  used.forEach((v, k) => { const t = Math.min(1, Math.max(0, 1 - (p[3 * v + 1] - brim) / 10)), share = t * t * (3 - 2 * t); for (let c = 0; c < 3; c++) positions[3 * k + c] = p[3 * v + c] + share * (ovary[c] - last[c] / count); });
  vessel.positions = positions; vessel.indices = Uint32Array.from(kept, v => slot.get(v)); delete vessel.tones;
}
/* her bladder, rectum and bowel are his, and he had no uterus: where they would pass through hers, they give way,
   and so do the muscles of his pelvic floor, which had no opening for a vagina */
const PELVIC_FLOOR = /levator ani|pubococcygeus|puborectalis|iliococcygeus|anal sphincter/i;
{
  /* what they give way to is each solid organ on its own: her uterus with its cervix and vagina, and each ovary. Not the
     ligaments, which run forward and out to the groin: taken with the uterus they made everything between count as inside it */
  const solid = pattern => { const meshes = added.filter(mesh => pattern.test(mesh.name) && !/ligament|pouch/i.test(mesh.name)); if (!meshes.length) throw new Error(`nothing scanned matches ${pattern}`); return { grid: obstacleOf(meshes), centre: centreOf(meshes), ...bounds(Float32Array.from(meshes.flatMap(mesh => [...mesh.positions]))) }; };
  const uterus = solid(/uterus|cervi|vagina/i), obstacles = [uterus, solid(/^Left ovary$/), solid(/^Right ovary$/)];
  const near = (structure, { min, max }) => { const box = bounds(structure.positions); return ![0, 1, 2].some(c => box.min[c] > max[c] + 1 || box.max[c] < min[c] - 1); };
  /* the shared small bowel stays one piece: where its lowest loops would lie in her uterus, all of it is lifted clear */
  {
    const { grid, centre } = uterus;
    const inside = lift => shared.reduce((count, { positions }) => {
      for (let k = 0; k < positions.length; k += 3) {
        const [index] = grid.nearest(positions[k], positions[k + 1] + lift, positions[k + 2], 3);
        if (index < 0) continue;
        const p = [0, 1, 2].map(c => grid.points[3 * index + c]), out = p.map((value, c) => value - centre[c]), length = Math.hypot(...out) || 1;
        if (((positions[k] - p[0]) * out[0] + (positions[k + 1] + lift - p[1]) * out[1] + (positions[k + 2] - p[2]) * out[2]) / length < 0.25) count++;
      }
      return count;
    }, 0);
    let lift = 0;
    while (lift < 5 && inside(lift) > 0) lift += 0.25;
    for (const { positions } of shared) for (let k = 1; k < positions.length; k += 3) positions[k] += lift;
    console.log(`  her small bowel lifted ${lift} cm clear of her uterus`);
  }
  /* His sigmoid colon loops through the place her uterus has, and his rectum stands where her cervix and vagina come
     back: her organs lay inside them, in the bowel's own hollow, where no point of the bowel's wall is inside hers and
     nothing was pushed. The bowel there makes way as a whole: all of it within reach of her organs moves one way, most
     at their middle and less with distance to nothing at twice the reach, by as little as leaves none of them inside it. */
  {
    const within = added.filter(mesh => /uterus|uterine segment|cervi|vagina|ovary|uterine tube/i.test(mesh.name) && !/ligament|pouch/i.test(mesh.name));
    const points = within.flatMap(mesh => Array.from({ length: mesh.positions.length / 3 }, (_, v) => Array.from(mesh.positions.subarray(3 * v, 3 * v + 3)))), centre = centreOf(within);
    const makeWay = (pattern, direction, reach, most) => {
      const bowel = structures.filter(structure => structure.layer === 'organs' && pattern.test(structure.name)), length = Math.hypot(...direction), way = direction.map(value => value / length);
      const share = (x, y, z) => { const t = Math.min(1, Math.max(0, Math.hypot(x - centre[0], y - centre[1], z - centre[2]) / reach - 1)); return 1 - t * t * (3 - 2 * t); };
      const moved = (mesh, by) => { const positions = mesh.positions.slice(); for (let k = 0; k < positions.length; k += 3) { const w = by * share(positions[k], positions[k + 1], positions[k + 2]); for (let c = 0; c < 3; c++) positions[k + c] += w * way[c]; } return positions; };
      const inside = by => bowel.reduce((count, mesh) => { const test = new InsideTest({ positions: moved(mesh, by), indices: mesh.indices }, 0.25); return count + points.filter(p => test.inside(...p) === true).length; }, 0);
      const before = inside(0);
      let by = 0;
      while (by < most && inside(by) > 0) by += 0.25;
      if (inside(by) > 0) throw new Error(`her colon cannot make way for her uterus within ${most} cm`);
      if (by > 0) by += 0.5;   // and a little clear of them
      for (const mesh of bowel) mesh.positions.set(moved(mesh, by));
      console.log(`  her colon makes way for her uterus and ovaries: ${before} of their points lay inside it; moved ${by} cm`);
    };
    makeWay(V2 ? /^(Descending|Sigmoid) colon$/ : /^Descending colon$/, [0.3, 1, 0.5], 7, 10);   // up, forward and to its own side: her spine and sacrum are behind it
    /* The rectum has no such room: her sacrum is behind it. It is flattened, as a rectum is behind a vagina: at each
       height its depth front to back is fitted between the front of her sacrum and coccyx and the back of her vagina
       and cervix, and never under THIN cm. */
    {
      const THIN = 0.8, GAP = 0.3, STEP = 1, rectum = hers('Rectum'), spine = structures.filter(structure => structure.layer === 'skeleton' && /^Sacrum$|coccy/i.test(structure.name)), levels = new Map();
      const level = y => { const key = Math.round(y / STEP); let had = levels.get(key); if (!had) levels.set(key, had = { back: -Infinity, front: Infinity, from: Infinity, to: -Infinity }); return had; };
      for (const bone of spine) for (let k = 0; k < bone.positions.length; k += 3) if (Math.abs(bone.positions[k]) < 2.5) { const at = level(bone.positions[k + 1]); at.back = Math.max(at.back, bone.positions[k + 2]); }
      for (const p of points) if (Math.abs(p[0]) < 3) { const at = level(p[1]); at.front = Math.min(at.front, p[2]); }
      for (const mesh of rectum) for (let k = 0; k < mesh.positions.length; k += 3) { const at = level(mesh.positions[k + 1]); at.from = Math.min(at.from, mesh.positions[k + 2]); at.to = Math.max(at.to, mesh.positions[k + 2]); }
      /* at each level: z goes from [from, to] onto [low, high] */
      const fit = new Map();
      for (const [key, at] of levels) {
        if (at.from === Infinity) continue;
        const high = Math.min(at.to, at.front - GAP), low = Math.min(Math.max(at.from, at.back + GAP), high - THIN);
        fit.set(key, { scale: Math.min(1, (high - low) / Math.max(at.to - at.from, THIN)), low, from: at.from, to: at.to });
      }
      const keys = [...fit.keys()].sort((a, b) => a - b);
      let flattened = 0;
      for (const mesh of rectum) for (let k = 0; k < mesh.positions.length; k += 3) {
        const place = mesh.positions[k + 1] / STEP, below = Math.max(keys[0], Math.min(keys.at(-1), Math.floor(place))), above = Math.min(keys.at(-1), below + 1), t = Math.min(1, Math.max(0, place - below));
        const one = fit.get(below), two = fit.get(above), z = mesh.positions[k + 2], onto = level => level.low + (Math.min(level.to, Math.max(level.from, z)) - level.from) * level.scale, zOne = onto(one), zTwo = onto(two), moved = zOne + (zTwo - zOne) * t;
        flattened = Math.max(flattened, Math.abs(moved - z));
        mesh.positions[k + 2] = moved;
      }
      console.log(`  her rectum flattened between her sacrum and her vagina: its wall moved up to ${flattened.toFixed(1)} cm`);
    }
  }
  let cleared = 0;
  for (const structure of structures) {
    if (structure.layer !== 'organs' && structure.layer !== 'vessels' && !PELVIC_FLOOR.test(structure.name)) continue;
    for (const obstacle of obstacles) if (near(structure, obstacle)) cleared += pushOutOf(structure, obstacle.grid, obstacle.centre, { gap: 0.25, reach: 3 });
  }
  console.log(`  his bladder, rectum and bowel kept clear of her uterus: ${cleared} points moved`);
  /* the points of the bladder pushed clear of the uterus stand out of it as corners, so it is rounded off again */
  { const bladder = hers('Urinary bladder')[0], floor = bounds(bladder.positions).min[1]; soften(bladder, V2 ? 40 : 8, (x, y) => y < floor + (V2 ? 0.8 : 1.5)); }   // its neck, where the urethra leaves it, stays where it is
}

/* ---------- Soft parts out of bone ---------- */
/* v2: her bones keep their shapes and the soft parts round them were bent, so here and there one runs into a bone; they are pressed out as his were (scripts/v2/press.py; PYTHON names the Python that has numpy and scipy) */
if (V2) {
  const stem = fileURLToPath(new URL('../../build/female-press', import.meta.url)), all = [...structures.filter(structure => structure !== skin).map(structure => ({ structure, group: structure.part.group })), ...added.map(structure => ({ structure, group: structure.group }))];
  writeStore(stem, all.map(({ structure, group }) => ({ ...structure, positions: Float32Array.from(structure.positions), indices: Uint32Array.from(structure.indices), fields: { name: structure.name, layer: structure.layer, group } })));
  console.log(execFileSync(process.env.PYTHON || 'python3', [fileURLToPath(new URL('../v2/press_file.py', import.meta.url)), stem], { encoding: 'utf8' }).trim());
  readPoints(stem).forEach((points, k) => all[k].structure.positions.set(points));
}

/* ---------- Her scanned breasts ---------- */
/* what of a breast is too small for the scan to have caught, and is modelled on her own skin instead (breast-surface.mjs) */
const MODELLED_ON_SKIN = /nipple$|areola$|areolar tubercles$|lactiferous sinuses$|^fat of (left|right) breast$/i, onSkin = [];
/* The scan's breasts are a heavier, older woman's. Each is fitted into the breast of her skin: its nipple under the tip,
   its back on her chest wall, its top, bottom and sides inside the breast's own, each side of the nipple scaled on its
   own (the scan's nipple sits low on the breast). */
for (const [side, word, sign] of [['left', 'Left', 1], ['right', 'Right', -1]]) {
  const gland = await read(`${root}/Skin/Human Reference Atlas (GLB)/HRA_${side}_mammary_gland_female_vh.glb`);
  const nipple = centreOf(gland.filter(mesh => /nipple/.test(mesh.raw))), from = bounds(Float32Array.from(gland.flatMap(mesh => [...mesh.positions])));
  /* her breast: the skin MakeHuman gives to it on this side; its tip is its most forward point */
  const low = [Infinity, Infinity], high = [-Infinity, -Infinity];
  let tip = null;
  for (let v = 0; v < breast.length; v++) {
    const p = skin.positions.subarray(3 * v, 3 * v + 3);
    if (breast[v] < 0.3 || p[0] * sign < 0) continue;
    for (let c = 0; c < 2; c++) { low[c] = Math.min(low[c], p[c]); high[c] = Math.max(high[c], p[c]); }
    if (!tip || p[2] > tip[2]) tip = Array.from(p);
  }
  /* her chest wall behind the tip: the front of the muscle and rib there */
  let wall = -Infinity;
  for (const structure of structures) {
    if (structure.layer !== 'muscles' && structure.layer !== 'skeleton') continue;
    const p = structure.positions;
    for (let k = 0; k < p.length; k += 3) if (Math.hypot(p[k] - tip[0], p[k + 1] - tip[1]) < 1.5 && p[k + 2] < tip[2]) wall = Math.max(wall, p[k + 2]);
  }
  const front = tip[2] - 0.3, depth = front - (wall + 0.15);
  const INSET = 0.8;   // of the way from the tip to the breast's edge
  const scale = [0, 1].map(c => [INSET * (tip[c] - low[c]) / (nipple[c] - from.min[c]), INSET * (high[c] - tip[c]) / (from.max[c] - nipple[c])]);
  const place = p => [tip[0] + (p[0] - nipple[0]) * scale[0][p[0] < nipple[0] ? 0 : 1], tip[1] + (p[1] - nipple[1]) * scale[1][p[1] < nipple[1] ? 0 : 1], front + (p[2] - nipple[2]) * depth / (nipple[2] - from.min[2])];
  for (const mesh of gland) if (!MODELLED_ON_SKIN.test(mesh.name)) added.push({ ...warpMesh(mesh, (x, y, z) => place([x, y, z])), name: mesh.name, layer: 'organs', group: 'breast' });
  const base = [(low[0] + high[0]) / 2, (low[1] + high[1]) / 2, wall + 0.15];
  /* the mound of fat runs as far from the tip as the scanned gland is placed, and no further up or down than a little more than it is wide: the skin's own breast area runs on up toward the collarbone */
  const sideways = [INSET * (tip[0] - low[0]), INSET * (high[0] - tip[0])], most = 1.2 * Math.max(...sideways);
  const made = [...breastSurface(word, skin, tip, base), breastFat(side, skin, tip, wall, [...sideways, Math.min(most, INSET * (tip[1] - low[1])), Math.min(most, INSET * (high[1] - tip[1]))])];
  if (gland.filter(mesh => MODELLED_ON_SKIN.test(mesh.name)).length !== made.length) throw new Error(`${side} breast: the scan's parts ${gland.filter(mesh => MODELLED_ON_SKIN.test(mesh.name)).map(mesh => mesh.name).join(', ')} are not the five that are modelled`);
  for (const part of made) onSkin.push({ ...part, layer: 'organs', group: 'breast' });
  console.log(`  ${side} breast: ${(high[0] - low[0]).toFixed(1)} cm wide, ${(high[1] - low[1]).toFixed(1)} cm high, ${depth.toFixed(1)} cm from chest wall to nipple (the scan's: ${(from.max[0] - from.min[0]).toFixed(1)}, ${(from.max[1] - from.min[1]).toFixed(1)}, ${(nipple[2] - from.min[2]).toFixed(1)})`);
}
/* the scanned breast is kept deeper under her skin than the rest: round the nipple her skin dips inward, and the flat
   faces of the scan's coarse lobes, between points that lie under it, cut out through the dip */
console.log(`  her scanned parts kept under the skin: ${keepUnder(skin, added.filter(mesh => mesh.group !== 'breast'), { lining })}; her scanned breasts: ${keepUnder(skin, added.filter(mesh => mesh.group === 'breast'), { lining, gap: 0.4 })}`);

/* ---------- Her vulva, clitoris and urethra, modelled ---------- */
const vulva = vulvaSkin(skin, detail, detail.outward);
const inner = detailParts(detail), UNDER_HER_SKIN = 0.3;   // cm: the page draws each part with a dark outline a millimetre or two outside it, which showed through skin any nearer
console.log(`  her vulva's inner parts tucked under her skin: ${tuckUnder(vulva.whole, inner, UNDER_HER_SKIN)}`);
const modelled = [...inner, ...vulva.parts];
console.log(`  urethra drawn ${joinToBladder(modelled.find(part => part.name === 'Urethra'), hers('Urinary bladder')[0]).toFixed(1)} cm up to her bladder`);

/* ---------- Assembly ---------- */
const assembly = new Assembly('female', HEIGHT);
/* his structures were rid of repeats when he was assembled: two of his that come out alike in her to half a
   centimetre (two short pieces of one vein, side by side) are still two */
for (const structure of structures) {
  const { part } = structure, isSkin = structure.layer === 'skin';
  assembly.add({ name: structure.name, layer: structure.layer, group: part.group, source: isSkin ? 'MakeHuman' : part.source, fitted: !isSkin, id: part.id, concept: part.concept }, isSkin ? vulva.skin : structure, { prepared: true, distinct: true });
}
/* her scanned vagina is not drawn: the scan took in the tissue round it, and gives a slab 6 cm wide where the vagina
   is a flattened tube about half that. The modelled one is drawn in its place; the scanned one has still set where
   the cervix and uterus sit, and what the organs round it keep clear of. */
for (const mesh of added) if (mesh.name !== 'Vagina') assembly.add({ name: mesh.name, layer: mesh.layer, group: mesh.group, source: 'NIH female' }, mesh);
/* the modelled skin comes with its own shading, which simplifying would lose */
for (const part of modelled) assembly.add({ name: part.name, layer: part.layer, group: part.group, source: 'Wooten Labs' }, part, { prepared: part.layer === 'skin' });
/* built to their final shape, a few hundred triangles each: simplifying would only spoil them */
for (const part of onSkin) assembly.add({ name: part.name, layer: part.layer, group: part.group, source: 'Wooten Labs' }, part, { prepared: true });
console.log(`female: ${structures.length} structures from the male body, ${added.length} scanned, ${modelled.length + onSkin.length} modelled`);
await assembly.write(builtFolder('female'));

/* ---------- Her clothing ---------- */
{
  const clothes = `${root}/MakeHuman clothes (CC0)/clothes`;
  const restSkin = { positions: rest.positions, indices: rest.indices }, isLining = (a, b, c) => lining[a] || lining[b] || lining[c];
  /* linear colours (as glTF stores them): a slate-blue top (#3c4c64 on screen) and charcoal shorts (#40444f) */
  const garments = [];
  for (const [label, name, pick, colour] of [['Top', 'female_sportsuit01', piece => piece.high > 0.6, [0.045, 0.072, 0.127]], ['Shorts', 'female_casualsuit02', piece => piece.high < 0.62, [0.051, 0.058, 0.078]]]) {
    /* a suit is a top and a bottom: its pieces are told apart by how high they reach, as a share of her rest height */
    const height = rest.positions.reduce((top, value, k) => (k % 3 === 1 ? Math.max(top, value) : top), 0);
    const pieces = readGarment(clothes, name, rest.all).filter(piece => pick({ high: piece.positions.reduce((top, value, k) => (k % 3 === 1 ? Math.max(top, value) : top), 0) / height }));
    if (!pieces.length) throw new Error(`no ${label.toLowerCase()} in ${name}`);
    pieces.forEach((piece, k) => {
      const positions = wear(piece, restSkin, skin, { skip: isLining });
      garments.push({ name: k ? `${label} (part ${k + 1})` : label, positions, colours: Array.from({ length: positions.length / 3 }, () => colour).flat(), indices: piece.indices });
    });
  }
  console.log(`female clothing: ${await writeClothing(garments, new URL('clothing.glb', builtFolder('female')))}`);
}
