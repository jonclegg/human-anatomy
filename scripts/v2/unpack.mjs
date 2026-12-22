// Writes a built body (site/v2/data/<sex>/), exactly as the page loads it, in the build's own mesh format, so that
// audit.py and render.py can look at it: <out>.bin and <out>.json, with the page's colour of each structure.
// Usage: BODY_SITE=v2 node scripts/v2/unpack.mjs <male|female> <out>
import { readParts, readLayer } from '../body/built.mjs';
import { LAYERS } from '../body/systems.mjs';
import { colourOf } from '../../site/v2/parts.mjs';
import { writeStore } from './store.mjs';

const [sex, out] = process.argv.slice(2), { parts } = readParts(sex), index = [];
for (const layer of LAYERS) for (const piece of await readLayer(sex, layer)) { const { name, group } = parts[piece.part]; index.push({ ...piece, fields: { name, layer, group, colour: colourOf(parts[piece.part]) } }); }
writeStore(out, index);
console.log(`${sex}: ${index.length} structures`);
