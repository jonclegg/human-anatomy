// Carries one whole body onto another skin. The source body is a real one whose skin and insides belong together (the
// BodyParts3D man). The MakeHuman mesh is first laid onto his skin, vertex by vertex (posed to his skeleton, then
// drawn onto his skin surface), so every MakeHuman vertex marks a known spot on him: this nipple, that knuckle. The
// same mesh with other morph targets, put through the same pose, is the new body's skin. One smooth deformation (a
// thin-plate spline) then takes each marked spot on his skin to the same vertex of the new skin, and everything inside
// him follows. The pose does not change and the skin points correspond exactly, so nothing is torn or folded and what
// lay under his skin lies under the new one.
import { readMakeHuman, poseMakeHuman, landmarksOf } from './makehuman.mjs';
import { PointGrid, thinPlateSpline, spread, fitSimilarity, applyAffine } from './fit.mjs';
import { vertexNormals, InsideTest, InsideAllWays, pushOutOver } from './clearance.mjs';
import { landmarks, handAndFootPairs, fitHandsAndFeet, withDepth } from './landmarks.mjs';
import { bounds, refine } from './mesh.mjs';

/* points spread over a mesh's surface no further apart than spacing (cm), each with its triangle's normal */
export function surfaceSamples({ positions, indices }, spacing, skip = () => false) {
  const points = [], normals = [], corners = [], weights = [];
  for (let t = 0; t < indices.length; t += 3) {
    if (skip(indices[t], indices[t + 1], indices[t + 2])) continue;
    const [a, b, c] = [0, 1, 2].map(k => [0, 1, 2].map(axis => positions[3 * indices[t + k] + axis]));
    const u = [0, 1, 2].map(k => b[k] - a[k]), v = [0, 1, 2].map(k => c[k] - a[k]);
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], area = Math.hypot(...n);
    if (area < 1e-9) continue;
    const steps = Math.max(1, Math.ceil(Math.max(Math.hypot(...u), Math.hypot(...v)) / spacing));
    for (let i = 0; i <= steps; i++) for (let j = 0; i + j <= steps; j++) {
      const s = i / steps, r = j / steps;
      points.push(a[0] + s * u[0] + r * v[0], a[1] + s * u[1] + r * v[1], a[2] + s * u[2] + r * v[2]);
      normals.push(n[0] / area, n[1] / area, n[2] / area);
      corners.push(indices[t], indices[t + 1], indices[t + 2]); weights.push(1 - s - r, s, r);
    }
  }
  return { points: Float32Array.from(points), normals: Float32Array.from(normals), corners: Uint32Array.from(corners), weights: Float32Array.from(weights) };
}

/* A surface's triangles, kept by the centimetre cells each one crosses, to find the point of the surface nearest a place. */
export class Surface {
  constructor({ positions, indices }, cell = 1) {
    this.positions = positions; this.cell = cell; this.cells = new Map();
    const corners = [], normals = [];
    for (let t = 0; t < indices.length; t += 3) {
      const [a, b, c] = [0, 1, 2].map(k => [0, 1, 2].map(axis => positions[3 * indices[t + k] + axis]));
      const u = [0, 1, 2].map(k => b[k] - a[k]), v = [0, 1, 2].map(k => c[k] - a[k]);
      const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], area = Math.hypot(...n);
      if (area < 1e-9) continue;
      const triangle = normals.length / 3;
      corners.push(...a, ...b, ...c); normals.push(n[0] / area, n[1] / area, n[2] / area);
      const low = [0, 1, 2].map(axis => Math.floor(Math.min(a[axis], b[axis], c[axis]) / cell)), high = [0, 1, 2].map(axis => Math.floor(Math.max(a[axis], b[axis], c[axis]) / cell));
      for (let i = low[0]; i <= high[0]; i++) for (let j = low[1]; j <= high[1]; j++) for (let k = low[2]; k <= high[2]; k++) {
        const key = this.key(i, j, k);
        let list = this.cells.get(key); if (!list) this.cells.set(key, list = []);
        list.push(triangle);
      }
    }
    this.corners = Float64Array.from(corners); this.normals = Float64Array.from(normals); this.seen = new Int32Array(normals.length / 3).fill(-1); this.query = 0; this.found = -1;
  }
  key(i, j, k) { return ((i + 512) * 1024 + (j + 512)) * 1024 + (k + 512); }
  /* the point of triangle t nearest p (Ericson, Real-Time Collision Detection 5.1.5), written into out */
  onTriangle(t, px, py, pz, out) {
    const q = this.corners, o = 9 * t;
    const ax = q[o], ay = q[o + 1], az = q[o + 2], abx = q[o + 3] - ax, aby = q[o + 4] - ay, abz = q[o + 5] - az, acx = q[o + 6] - ax, acy = q[o + 7] - ay, acz = q[o + 8] - az;
    const apx = px - ax, apy = py - ay, apz = pz - az;
    const d1 = abx * apx + aby * apy + abz * apz, d2 = acx * apx + acy * apy + acz * apz;
    let v, w;
    if (d1 <= 0 && d2 <= 0) { v = 0; w = 0; } else {
      const bpx = apx - abx, bpy = apy - aby, bpz = apz - abz, d3 = abx * bpx + aby * bpy + abz * bpz, d4 = acx * bpx + acy * bpy + acz * bpz;
      if (d3 >= 0 && d4 <= d3) { v = 1; w = 0; } else {
        const vc = d1 * d4 - d3 * d2;
        if (vc <= 0 && d1 >= 0 && d3 <= 0) { v = d1 / (d1 - d3); w = 0; } else {
          const cpx = apx - acx, cpy = apy - acy, cpz = apz - acz, d5 = abx * cpx + aby * cpy + abz * cpz, d6 = acx * cpx + acy * cpy + acz * cpz;
          if (d6 >= 0 && d5 <= d6) { v = 0; w = 1; } else {
            const vb = d5 * d2 - d1 * d6;
            if (vb <= 0 && d2 >= 0 && d6 <= 0) { v = 0; w = d2 / (d2 - d6); } else {
              const va = d3 * d6 - d5 * d4;
              if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { w = (d4 - d3) / (d4 - d3 + d5 - d6); v = 1 - w; }
              else { const sum = va + vb + vc; v = vb / sum; w = vc / sum; }
            }
          }
        }
      }
    }
    out[0] = ax + v * abx + w * acx; out[1] = ay + v * aby + w * acy; out[2] = az + v * abz + w * acz;
  }
  /* the nearest point, within reach, of a triangle whose normal lies within `facing` (a cosine) of (nx, ny, nz):
     written into out, and its distance returned (its triangle is then this.found); Infinity if there is none. A
     `facing` below -1 takes any triangle. */
  nearestFacing(px, py, pz, nx, ny, nz, facing, reach, out) {
    const { cell, normals, seen } = this, query = this.query++, point = [0, 0, 0];
    let best = Infinity;
    for (let i = Math.floor((px - reach) / cell); i <= Math.floor((px + reach) / cell); i++) for (let j = Math.floor((py - reach) / cell); j <= Math.floor((py + reach) / cell); j++) for (let k = Math.floor((pz - reach) / cell); k <= Math.floor((pz + reach) / cell); k++) {
      const list = this.cells.get(this.key(i, j, k));
      if (!list) continue;
      for (const t of list) {
        if (seen[t] === query) continue;
        seen[t] = query;
        if (normals[3 * t] * nx + normals[3 * t + 1] * ny + normals[3 * t + 2] * nz < facing) continue;
        this.onTriangle(t, px, py, pz, point);
        const d = Math.hypot(point[0] - px, point[1] - py, point[2] - pz);
        if (d < best) { best = d; this.found = t; out[0] = point[0]; out[1] = point[1]; out[2] = point[2]; }
      }
    }
    return best <= reach ? best : Infinity;
  }
}

/**
 * Draws a posed MakeHuman mesh onto a skin surface. Each round, every vertex looks for the nearest point of the skin
 * that faces the same way; the mesh then moves toward those points as a sheet that resists stretching (each edge keeps
 * its vector as far as it can), stiff at first and looser each round, so a vertex slides little along the skin and the
 * mesh keeps its layout: a knee stays a knee. Vertices where free(v) is false take no target of their own and follow
 * their neighbours.
 * The nearest point is the true one, on the skin's triangles, not the nearest of a set of samples: a vertex's target
 * then moves no more than the vertex does, so a change to the skin in one place (the mouth) leaves the mesh as it was
 * a few edges away, and how the skin is cut into triangles does not matter.
 * apart(x, y, z): true where the skin covers something the mesh has no part for (his genitals, under a mesh that is
 * smooth there). A vertex whose nearest point of the skin is such a place takes no target that round and follows
 * its neighbours.
 * Returns { positions, matched: per vertex, whether it found the skin in the last round }.
 */
export function drawOnto(mesh, skin, { free = () => true, apart = () => false, rounds = [[4, 8], [3, 4], [2.5, 2], [2, 1], [1.5, 0.5], [1.5, 0.3]], log = console.log } = {}) {
  /* a skin may be a shell with an inner wall facing into the body (BodyParts3D's is): only the wall that faces out is
     drawn onto, the one a short step along whose normal leaves the body. A point has left the body if, along any
     axis, it lies before the skin's first crossing or past its last: that turns on the skin nearby alone, so a
     change to the mouth cannot change the answer at the pelvis, as counting crossings up and down the body would. */
  const outer = [], test = new InsideAllWays(skin, 0.25), p = skin.positions;
  for (let t = 0; t < skin.indices.length; t += 3) {
    const [a, b, c] = [0, 1, 2].map(k => 3 * skin.indices[t + k]);
    const u = [0, 1, 2].map(k => p[b + k] - p[a + k]), v = [0, 1, 2].map(k => p[c + k] - p[a + k]);
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], area = Math.hypot(...n);
    if (area < 1e-9) continue;
    if (!test.between(...[0, 1, 2].map(k => (p[a + k] + p[b + k] + p[c + k]) / 3 + 0.15 * n[k] / area))) outer.push(skin.indices[t], skin.indices[t + 1], skin.indices[t + 2]);
  }
  const count = mesh.positions.length / 3, surface = new Surface({ positions: p, indices: outer });
  const neighbours = Array.from({ length: count }, () => new Set());
  for (let t = 0; t < mesh.indices.length; t += 3) for (const [a, b] of [[0, 1], [1, 2], [2, 0]]) { neighbours[mesh.indices[t + a]].add(mesh.indices[t + b]); neighbours[mesh.indices[t + b]].add(mesh.indices[t + a]); }
  const list = neighbours.map(set => [...set]);
  let x = Float64Array.from(mesh.positions), matched = new Uint8Array(count);
  for (const [reach, stiffness] of rounds) {
    const normal = vertexNormals({ positions: x, indices: mesh.indices }), goal = new Float64Array(count * 3), point = [0, 0, 0];
    matched = new Uint8Array(count);
    let total = 0, found = 0;
    for (let v = 0; v < count; v++) {
      if (!free(v)) continue;
      /* facing the same way: the nearest of all may be the wrong side of a thin part, or the side of the chest where
         the arm hangs close */
      const distance = surface.nearestFacing(x[3 * v], x[3 * v + 1], x[3 * v + 2], normal[3 * v], normal[3 * v + 1], normal[3 * v + 2], 0.35, reach, point);
      if (distance === Infinity || apart(point[0], point[1], point[2])) continue;
      matched[v] = 1; goal.set(point, 3 * v); total += distance; found++;
    }
    const before = Float64Array.from(x);
    for (let sweep = 0; sweep < 60; sweep++) for (let v = 0; v < count; v++) {
      const around = list[v];
      for (let c = 0; c < 3; c++) {
        let sum = 0;
        for (const w of around) sum += x[3 * w + c] + before[3 * v + c] - before[3 * w + c];
        x[3 * v + c] = (matched[v] * goal[3 * v + c] + stiffness * sum) / (matched[v] + stiffness * around.length);
      }
    }
    log(`  within ${reach} cm, stiffness ${stiffness}: ${found} of ${count} vertices found the skin, ${(total / found).toFixed(2)} cm away on average`);
  }
  return { positions: Float32Array.from(x), matched };
}

/* the parts of the eyeball itself (organs): they show through the eyelids, so they are placed whole and never tucked under the skin */
export const isGlobe = structure => structure.layer === 'organs' && /sclera|cornea|\blens\b|iris|retina|vitreous|choroid|corona ciliaris|anterior chamber|posterior chamber|pupil/i.test(structure.name);

/**
 * Brings under the skin whatever lies outside it or within gap (cm) beneath it. The source body has some of this of
 * its own (a vein, a band of fascia or a toe ligament that came from another model and runs just over his skin), and
 * a smooth deformation leaves a little more just at the surface.
 * First the layers under such a spot are pressed inward together: where something comes short of its place by N, all
 * that lies within reach of the skin there moves in, most at the surface and nothing at depth 0.8 + 2N, so a sheet of
 * muscle stays over its bone instead of being flattened into it; N is spread over the neighbouring skin, so the
 * pressing is a shallow dish, not a dent. Then anything still out goes straight to its place under the nearest point of
 * the skin: bone a little deeper than muscle, vessels and nerves a little shallower.
 * lining: per skin vertex, true where the skin faces into the body (the lining of the mouth): not a surface to bring
 * anything under. thin: per skin vertex, true on the hands and feet, where there is no depth to press into.
 * A structure may be marked ownSkin: scanned with this skin, so only a slight poke through it is corrected.
 * share(x, y, z): from 1 where all of this applies to 0 where none does (a region whose skin cannot be trusted); in
 * between, the layers are pressed by that share and nothing is put in place. openings: the skin has holes (eyes, ear
 * canals), so a point counts as outside only on better evidence (InsideAllWays).
 */
export function keepUnder(skin, structures, { gap = 0.2, reach = 5, lining = null, thin = null, share = () => 1, openings = false } = {}) {
  const count = skin.positions.length / 3;
  const test = new InsideAllWays(skin, 0.25, openings ? 2 : 1), samples = surfaceSamples(skin, 0.3, (a, b, c) => lining && (lining[a] || lining[b] || lining[c]));
  /* a skin may be a shell with an inner wall facing into the body (BodyParts3D's is): only the wall that faces out
     counts, the one a short step along whose normal leaves the body */
  const kept = [];
  for (let k = 0; k < samples.points.length; k += 3) if (test.inside(samples.points[k] + 0.15 * samples.normals[k], samples.points[k + 1] + 0.15 * samples.normals[k + 1], samples.points[k + 2] + 0.15 * samples.normals[k + 2]) !== true) kept.push(k / 3);
  const outer = Float32Array.from(kept.flatMap(i => [samples.points[3 * i], samples.points[3 * i + 1], samples.points[3 * i + 2]])), normals = Float32Array.from(kept.flatMap(i => [samples.normals[3 * i], samples.normals[3 * i + 1], samples.normals[3 * i + 2]]));
  samples.corners = Uint32Array.from(kept.flatMap(i => [samples.corners[3 * i], samples.corners[3 * i + 1], samples.corners[3 * i + 2]]));
  samples.weights = Float32Array.from(kept.flatMap(i => [samples.weights[3 * i], samples.weights[3 * i + 1], samples.weights[3 * i + 2]]));
  const grid = new PointGrid(outer, 1);
  const inner = lining && new PointGrid(surfaceSamples(skin, 0.3, (a, b, c) => !(lining[a] || lining[b] || lining[c])).points, 1);
  /* a point's place against the skin: the nearest skin sample, and its depth under it (negative outside) */
  const locate = (x, y, z, within) => {
    /* On a hand or a foot the nearest skin decides alone, inside or outside by which side of it the point is on: a
       column from the top of a foot runs on up through the trunk above it, and calls a point over the foot inside. */
    if (thin) {
      const [index, distance] = grid.nearest(x, y, z, 1.5);
      if (index >= 0 && thin[samples.corners[3 * index]]) {
        const depth = (outer[3 * index] - x) * normals[3 * index] + (outer[3 * index + 1] - y) * normals[3 * index + 1] + (outer[3 * index + 2] - z) * normals[3 * index + 2];
        return depth < within ? { index, distance, depth: depth >= 0 ? depth : -distance, inside: depth >= 0 } : null;
      }
    }
    const judged = test.inside(x, y, z);
    const [index, distance] = grid.nearest(x, y, z, judged === true ? within : reach);
    if (index < 0) return judged === false ? { index: -1 } : null;
    const depth = (outer[3 * index] - x) * normals[3 * index] + (outer[3 * index + 1] - y) * normals[3 * index + 1] + (outer[3 * index + 2] - z) * normals[3 * index + 2];
    /* where the columns cannot say (beside an opening or a gap in the skin, or where only one of them calls a point
       outside), the nearest skin decides: a point within two centimetres on its outer side is outside, one just under
       it is inside, and anything else there is left alone */
    if (judged === null && !(distance < 2 && depth < -0.05) && !(distance < within && depth >= -0.05)) return null;
    const inside = judged === true || (judged === null && depth >= -0.05);
    /* nearer the lining than the outer skin: in the mouth or behind the eyelids, where it belongs, unless it has come
       out past the outer skin there (a tooth through a lip) */
    if (inner && inner.nearest(x, y, z, distance)[0] >= 0 && (inside || depth > 0)) return null;
    /* on a skin with openings: judged outside, yet on the inner side of the nearest skin. The judgement is wrong there
       (behind an opening, such as an eye), and the point is left alone. On a closed skin such a point lies past a fold
       and goes under the nearest skin like any other. */
    if (openings && !inside && depth > 0) return null;
    return { index, distance, depth: inside ? depth : -distance, inside };
  };
  /* A built vessel or nerve is simplified to straight runs of a few centimetres. Where the skin curves inward over one
     (where a thigh meets the buttock), a run between two points that lie under the skin cuts out through it. Such a
     run, one whose middle comes out of the skin (or to within half a millimetre of it), is split, so its points can
     each be brought under; any other run is left as it is, and the files stay the size they were. */
  {
    const LONGEST = 0.6;
    const cuts = points => (u, v) => {
      if (Math.hypot(points[3 * u] - points[3 * v], points[3 * u + 1] - points[3 * v + 1], points[3 * u + 2] - points[3 * v + 2]) <= LONGEST) return false;
      const at = locate(...[0, 1, 2].map(c => (points[3 * u + c] + points[3 * v + c]) / 2), gap);
      return !!at && at.index >= 0 && at.depth < 0.05;
    };
    for (const structure of structures) {
      if (structure.layer !== 'vessels' && structure.layer !== 'nerves') continue;
      const finer = refine(structure, (a, b, c, points) => { const cut = cuts(points); return cut(a, b) || cut(b, c) || cut(c, a); }, 4);
      if (finer.indices.length === structure.indices.length) continue;
      structure.positions = finer.positions; structure.indices = finer.indices;
    }
  }
  /* how far short of its place the worst point under each skin vertex is, capped (more than that is a stray part, not a
     layer to make room for) and spread over the neighbouring skin */
  const MOST = 0.8;
  /* a structure scanned with this very skin (ownSkin) cannot truly lie far outside it: beyond this many cm the
     judgement, not the structure, is wrong (the skin has a gap there) */
  const OWN = 0.6;
  let short = new Float32Array(count);
  for (const structure of structures) {
    const p = structure.positions;
    for (let k = 0; k < p.length; k += 3) {
      const at = locate(p[k], p[k + 1], p[k + 2], gap);
      if (!at || at.index < 0 || at.depth >= gap || (at.inside && at.depth < -0.5)) continue;
      if (structure.ownSkin && !at.inside && at.distance > OWN) continue;
      if (share(p[k], p[k + 1], p[k + 2]) < 1) continue;
      for (let c = 0; c < 3; c++) { const v = samples.corners[3 * at.index + c]; if (!thin?.[v]) short[v] = Math.max(short[v], Math.min(MOST, gap - at.depth)); }
    }
  }
  const neighbours = Array.from({ length: count }, () => new Set());
  for (let t = 0; t < skin.indices.length; t += 3) for (const [a, b] of [[0, 1], [1, 2], [2, 0]]) { neighbours[skin.indices[t + a]].add(skin.indices[t + b]); neighbours[skin.indices[t + b]].add(skin.indices[t + a]); }
  for (let pass = 0; pass < 3; pass++) {
    const next = Float32Array.from(short);
    for (let v = 0; v < count; v++) { if (thin?.[v]) continue; let sum = 0, top = 0; for (const w of neighbours[v]) { sum += short[w]; top = Math.max(top, short[w]); } next[v] = Math.max(short[v], 0.6 * top, neighbours[v].size ? sum / neighbours[v].size : 0); }
    short = next;
  }
  const normal = vertexNormals(skin);
  let pressed = 0;
  for (const structure of structures) {
    const p = structure.positions;
    for (let k = 0; k < p.length; k += 3) {
      const at = locate(p[k], p[k + 1], p[k + 2], 0.8 + 2 * MOST);
      if (!at || at.index < 0 || (at.inside && at.depth < -0.5)) continue;
      let N = 0; const n = [0, 0, 0];
      for (let c = 0; c < 3; c++) { const v = samples.corners[3 * at.index + c], w = samples.weights[3 * at.index + c]; N += w * short[v]; for (let i = 0; i < 3; i++) n[i] += w * normal[3 * v + i]; }
      const deep = 0.8 + 2 * N;
      if (N < 0.01 || at.depth >= deep) continue;
      const move = share(p[k], p[k + 1], p[k + 2]) * N * (deep - Math.max(at.depth, gap - N)) / (deep - gap + N), length = Math.hypot(...n) || 1;
      for (let c = 0; c < 3; c++) p[k + c] -= move * n[c] / length;
      pressed++;
    }
  }
  const THIN = 0.08;
  const GAP = { skeleton: gap + 0.25, muscles: gap, organs: gap, vessels: gap - 0.08, nerves: gap - 0.08 };
  let moved = 0, most = 0, left = 0;
  const worst = new Map();
  for (const structure of structures) {
    const p = structure.positions, deep = GAP[structure.layer] ?? gap;
    let furthest = 0;
    for (let k = 0; k < p.length; k += 3) {
      const at = locate(p[k], p[k + 1], p[k + 2], deep);
      if (!at) continue;
      /* a finger or a toe is all bone under a millimetre or two of skin: there, everything keeps close under it */
      const under = at.index >= 0 && thin?.[samples.corners[3 * at.index]] ? (structure.layer === 'skeleton' ? THIN : 2.5 * THIN) : deep;
      if (at.index < 0) { left++; continue; }
      /* a structure scanned with this skin is only ever pressed, as a whole and smoothly: putting its few stray
         points in place one by one would leave the tip of a nose cartilage jagged */
      if (structure.ownSkin && !at.inside) continue;
      if (share(p[k], p[k + 1], p[k + 2]) < 1) continue;
      const { index } = at;
      /* outside: straight to its place beneath the nearest skin point (on a toe or a finger, moving it down to the
         plane of that point's surface would leave it beside the toe) */
      if (!at.inside) { for (let c = 0; c < 3; c++) p[k + c] = outer[3 * index + c] - under * normals[3 * index + c]; moved++; most = Math.max(most, at.distance); furthest = Math.max(furthest, at.distance); continue; }
      if (at.depth >= under || at.depth < -0.5) continue;
      for (let c = 0; c < 3; c++) p[k + c] += (at.depth - under) * normals[3 * index + c];
      moved++;
    }
    if (furthest > 1) worst.set(structure.name, furthest);
  }
  const names = [...worst].sort((a, b) => b[1] - a[1]).slice(0, 8).map(([name, by]) => `${name} ${by.toFixed(1)}`).join(', ');
  return `${pressed} points pressed inward with their layers; ${moved} then put in place, from up to ${most.toFixed(1)} cm outside; ${left} further than ${reach} cm outside left alone${names ? `; furthest out: ${names}` : ''}`;
}

/* The muscle and the plates of the eyelids lie in the few millimetres between the eyeball and the skin of the lids, round
   an opening. Put under the skin point by point like the rest, their edges were torn at the opening. They are laid
   there instead: each point keeps the place it was carried to (asCarried), seen from the middle of the eyeball, and its
   distance from there is brought between the eyeball and the skin in front of it. Further from the eyeball than
   NEAR times its radius, by degrees, a point stays where it is. Returns a line for the log. */
const LID = /orbicularis oculi$|^Tarsal plate|levator palpebrae/i;
function layLids(skin, lining, { centre, radius }, parts, asCarried) {
  const NEAR = 1.35, FAR = 1.7, IN_FRONT = 0.99;
  const { points } = surfaceSamples(skin, 0.1, (a, b, c) => [a, b, c].some(v => lining[v] || Math.hypot(...[0, 1, 2].map(axis => skin.positions[3 * v + axis] - centre[axis])) > 2.5 * radius)), lids = [];
  for (let k = 0; k < points.length; k += 3) { const way = [0, 1, 2].map(axis => points[k + axis] - centre[axis]), away = Math.hypot(...way); lids.push([way.map(value => value / away), away]); }
  if (!lids.length) throw new Error('no eyelids found round an eye');
  let laid = 0;
  parts.forEach((structure, which) => {
    const was = asCarried[which], p = structure.positions, [ON_THE_EYE, UNDER_THE_SKIN] = /orbicularis/i.test(structure.name) ? [0.07, 0.03] : [0.02, 0.08];   // the muscle lies in front of the plates
    for (let k = 0; k < p.length; k += 3) {
      const way = [0, 1, 2].map(axis => was[k + axis] - centre[axis]), away = Math.hypot(...way);
      if (away > FAR * radius || way[2] < 0.15 * away) continue;
      let cover = Infinity, best = IN_FRONT;
      for (const [direction, distance] of lids) { const facing = (direction[0] * way[0] + direction[1] * way[1] + direction[2] * way[2]) / away; if (facing > best) { best = facing; cover = distance; } }
      const to = Math.max(radius + ON_THE_EYE, Math.min(away, cover - UNDER_THE_SKIN, cover === Infinity ? radius + 0.13 - UNDER_THE_SKIN : Infinity)), t = Math.min(1, Math.max(0, (away / radius - NEAR) / (FAR - NEAR))), share = 1 - t * t * (3 - 2 * t);
      for (let axis = 0; axis < 3; axis++) p[k + axis] += share * (centre[axis] + way[axis] * to / away - p[k + axis]);
      laid++;
    }
  });
  return `${laid} points laid between the eyeball and the skin`;
}

/* the joints of the skeleton: the two bones that meet at each */
const SPINE = ['Sacrum', ...['Fifth', 'Fourth', 'Third', 'Second', 'First'].map(which => `${which} lumbar vertebra`), ...['Twelfth', 'Eleventh', 'Tenth', 'Ninth', 'Eighth', 'Seventh', 'Sixth', 'Fifth', 'Fourth', 'Third', 'Second', 'First'].map(which => `${which} thoracic vertebra`), ...['Seventh', 'Sixth', 'Fifth', 'Fourth', 'Third'].map(which => `${which} cervical vertebra`), 'Axis', 'Atlas'];
const JOINTS = [...SPINE.slice(1).map((name, k) => [SPINE[k], name]), ...['Left', 'Right'].flatMap(side => [[`${side} hip bone`, `${side} femur`], [`${side} femur`, `${side} tibia`], [`${side} femur`, `${side} patella`], [`${side} tibia`, `${side} fibula`],
    ['Manubrium', `${side} clavicle`], [`${side} clavicle`, `${side} scapula`], [`${side} scapula`, `${side} humerus`], [`${side} humerus`, `${side} ulna`], [`${side} humerus`, `${side} radius`], [`${side} radius`, `${side} ulna`]])];
const sizeOf = fit => Math.cbrt(fit[0] * (fit[4] * fit[8] - fit[5] * fit[7]) - fit[3] * (fit[1] * fit[8] - fit[2] * fit[7]) + fit[6] * (fit[1] * fit[5] - fit[2] * fit[4]));
/* the same turn at another size, about the middle of the points it was fitted to */
function resized(fit, points, size) {
  const middle = [0, 1, 2].map(axis => { let sum = 0; for (let k = axis; k < points.length; k += 3) sum += points[k]; return sum / (points.length / 3); }), place = applyAffine(fit, ...middle), linear = Array.from(fit.slice(0, 9), value => value * size / sizeOf(fit)), out = applyAffine([...linear, 0, 0, 0], ...middle);
  return Float64Array.from([...linear, ...place.map((value, axis) => value - out[axis])]);
}
/* where two of his bones meet: the middle between the places of each that lie nearest the other */
function jointOf(a, b, names) {
  const BESIDE = 0.5;
  const near = [new PointGrid(a.was, 1), new PointGrid(b.was, 1)], sides = [[a, near[1]], [b, near[0]]].map(([{ was }, other]) => { const close = []; for (let k = 0; k < was.length; k += 3) { const [at, away] = other.nearest(was[k], was[k + 1], was[k + 2], 3); if (at >= 0) close.push([away, k]); } return { was, close }; });
  const least = Math.min(...sides.flatMap(({ close }) => close.map(([away]) => away)));
  if (!Number.isFinite(least)) throw new Error(`${names.join(' and ')} do not meet in him`);
  const middles = sides.map(({ was, close }) => { const within = close.filter(([away]) => away < least + BESIDE); return [0, 1, 2].map(axis => within.reduce((sum, [, k]) => sum + was[k + axis], 0) / within.length); });
  return middles[0].map((value, axis) => (value + middles[1][axis]) / 2);
}
/* Each bone placed on its own meets its neighbours only roughly: her thigh and shin bones came out against each other
   where his leave half a centimetre for the cartilage, and her collarbone ran into her breastbone. So the bones are
   settled together: at each joint the two bones carry the middle of his joint to one place. In turn, each bone is laid
   again, as one rigid piece, through its own points as placed and, HOLD times as strongly, through the places where its
   joints now are; the pelvis and the breastbone, to which the rest is fixed, hardly give. placed: [{ members, was, fit }];
   the fits are replaced. Returns a line for the log. */
function settleJoints(placed) {
  const HOLD = 6, FIRM = 60, ROUNDS = 60, OWN = 60;
  const piece = name => { const found = placed.find(({ members }) => members.some(structure => structure.name === name)); if (!found) throw new Error(`no ${name} among the placed bones`); return found; };
  const joints = JOINTS.map(names => {
    const [a, b] = names.map(piece);
    return { names, a, b, at: jointOf(a, b, names) };
  });
  const apart = ({ a, b, at }) => { const p = applyAffine(a.fit, ...at), q = applyAffine(b.fit, ...at); return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };
  const before = joints.map(apart), first = placed.map(({ fit }) => fit);
  const own = placed.map(({ was, fit }) => { const step = Math.max(1, Math.floor(was.length / 3 / OWN)), from = [], to = []; for (let v = 0; v < was.length / 3; v += step) { const point = [was[3 * v], was[3 * v + 1], was[3 * v + 2]]; from.push(...point); to.push(...applyAffine(fit, ...point)); } return { from, to }; });
  for (let round = 0; round < ROUNDS; round++) placed.forEach((bone, which) => {
    const mine = joints.filter(({ a, b }) => a === bone || b === bone);
    if (!mine.length) return;
    const firm = bone.members.some(({ name }) => name === 'Sacrum' || name === 'Manubrium'), from = [], to = [];
    const times = firm ? FIRM : 1;
    for (let copy = 0; copy < times; copy++) { from.push(...own[which].from); to.push(...own[which].to); }
    const weight = Math.round(HOLD * own[which].from.length / 3);
    for (const { a, b, at } of mine) { const p = applyAffine(a.fit, ...at), q = applyAffine(b.fit, ...at), place = p.map((value, axis) => (value + q[axis]) / 2); for (let copy = 0; copy < weight; copy++) { from.push(...at); to.push(...place); } }
    bone.fit = fitSimilarity(Float32Array.from(from), Float32Array.from(to));
  });
  const after = joints.map(apart), worst = values => { const which = values.indexOf(Math.max(...values)); return `${values[which].toFixed(2)} cm (${joints[which].names.join(' and ')})`; };
  const moved = placed.map(({ was, fit }, which) => { const middle = [0, 1, 2].map(axis => was.reduce((sum, value, k) => (k % 3 === axis ? sum + value : sum), 0) / (was.length / 3)), p = applyAffine(first[which], ...middle), q = applyAffine(fit, ...middle); return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); });
  return `${joints.length} joints, apart by up to ${worst(before)} before and ${worst(after)} after; no bone moved more than ${Math.max(...moved).toFixed(2)} cm`;
}

/* The bones of a hand or a foot, fitted joint by joint, are bent by it: MakeHuman's foot is narrow, and her talus came out
   two thirds as wide as it should be, notched, and two centimetres under the shin bone. So each keeps its shape too.
   Every bone of it is `times` as large as his.
   Called before anything is moved, it takes note of his bones; what it returns, called once the hand or foot is fitted,
   lays each of them where the fit took it, as one rigid piece (the wrist and the palm as one, the ankle and the instep as
   one, the thumb and the bones of the fingers and toes each alone), brings each to its joint with the bone before it, from
   the forearm or shin out, and moves the soft parts about them, and her skin, as the bones round them went. */
function keepLimb(structures, side, limb, times) {
  const hand = limb === 'hand', low = side.toLowerCase(), one = pattern => new RegExp(`^${side} (${pattern})$`);
  const trunk = hand ? one('scaphoid|lunate|triquetral|pisiform|trapezium|trapezoid|capitate|hamate|(second|third|fourth|fifth) metacarpal bone') : new RegExp(`^${side} (talus|calcaneus|cuboid bone|(medial|intermediate|lateral) cuneiform bone|(first|second|third|fourth|fifth) metatarsal bone)$|^(Navicular bone|Sesamoid bones) of ${low} foot$`);
  const digits = hand ? ['thumb', 'index finger', 'middle finger', 'ring finger', 'little finger'] : ['big toe', 'second toe', 'third toe', 'fourth toe', 'little toe'];
  const bones = structures.filter(structure => structure.layer === 'skeleton'), note = members => ({ members, was: Float32Array.from(members.flatMap(({ positions }) => Array.from(positions))) });
  const bone = name => { const found = bones.find(structure => structure.name === name); if (!found) throw new Error(`no ${name}`); return found; };
  const pieces = [note(bones.filter(({ name }) => trunk.test(name)))], ORDINAL = ['first', 'second', 'third', 'fourth', 'fifth'], pairs = [];
  const stem = (hand ? ['radius', 'ulna'] : ['tibia', 'fibula']).map(name => bone(`${side} ${name}`)), root = pieces[0].members[0].name;
  pieces.push(...stem.map(structure => note([structure])));
  pairs.push(...(hand ? [[`${side} radius`, root]] : stem.map(({ name }) => [name, `${side} talus`])));
  if (hand) { pieces.push(note([bone(`${side} first metacarpal bone`)])); pairs.push([root, `${side} first metacarpal bone`]); }
  digits.forEach((digit, k) => {
    let last = `${side} ${ORDINAL[k]} ${hand ? 'metacarpal' : 'metatarsal'} bone`;
    for (const level of k ? ['Proximal', 'Middle', 'Distal'] : ['Proximal', 'Distal']) { const name = `${level} phalanx of ${low} ${digit}`; pieces.push(note([bone(name)])); pairs.push([last, name]); last = name; }
  });
  const holding = name => pieces.find(({ members }) => members.some(structure => structure.name === name)), joints = pairs.map(names => { const [from, to] = names.map(holding); return { from, to, at: jointOf(from, to, names) }; });
  return skin => {
    const now = ({ members }) => Float32Array.from(members.flatMap(({ positions }) => Array.from(positions)));
    const fitted = pieces.map(now); pieces.forEach((piece, k) => { piece.fit = fitSimilarity(piece.was, fitted[k]); if (!stem.includes(piece.members[0])) piece.fit = resized(piece.fit, piece.was, times); });
    let gap = 0;
    for (const to of new Set(joints.map(({ to }) => to))) {   // in the order they were listed: from the forearm or the shin out
      const mine = joints.filter(joint => joint.to === to), apart = mine.map(({ from, at }) => { const there = applyAffine(from.fit, ...at), here = applyAffine(to.fit, ...at); return there.map((value, axis) => value - here[axis]); });
      const shift = [0, 1, 2].map(axis => apart.reduce((sum, step) => sum + step[axis], 0) / apart.length);
      gap = Math.max(gap, Math.hypot(...shift)); for (let axis = 0; axis < 3; axis++) to.fit[9 + axis] += shift[axis];
    }
    const kept = new Set(pieces.flatMap(({ members }) => members)), bonesWere = [], moved = [], taken = new Set(), SPACING = 0.3;   // where the bones were, a point in each SPACING, and how it moved
    let furthest = 0;
    pieces.forEach(({ members, was, fit }, which) => {
      const held = stem.includes(members[0]);   // the forearm and the shin stay as they are
      let at = 0;
      for (const { positions } of members) for (let k = 0; k < positions.length; k += 3, at += 3) {
        const old = Array.from(positions.subarray(k, k + 3)), place = held ? old : applyAffine(fit, was[at], was[at + 1], was[at + 2]), step = place.map((value, c) => value - old[c]), key = `${which},${old.map(value => Math.floor(value / SPACING)).join(',')}`;
        if (!taken.has(key)) { taken.add(key); bonesWere.push(...old); moved.push(...step); }
        furthest = Math.max(furthest, Math.hypot(...step));
        positions.set(place, k);
      }
    });
    /* a soft part goes as the bones round it went, the nearest most: a point beside a joint goes between the two */
    const round = new PointGrid(Float32Array.from(bonesWere), 0.5), ROUND = 0.8, REACH = 4, box = bounds(Float32Array.from(pieces.filter(({ members }) => !stem.includes(members[0])).flatMap(piece => Array.from(now(piece)))));
    for (const { positions } of [skin, ...structures.filter(structure => !kept.has(structure))]) for (let k = 0; k < positions.length; k += 3) {
      const x = positions[k], y = positions[k + 1], z = positions[k + 2];
      if ([x, y, z].some((value, axis) => value < box.min[axis] - REACH || value > box.max[axis] + REACH)) continue;
      const [nearest, away] = round.nearest(x, y, z, REACH);
      if (nearest < 0) continue;
      const step = [0, 0, 0]; let total = 0;
      for (const other of round.within(x, y, z, away + ROUND)) {
        const weight = (1 - (Math.hypot(bonesWere[3 * other] - x, bonesWere[3 * other + 1] - y, bonesWere[3 * other + 2] - z) - away) / ROUND) ** 2;
        for (let c = 0; c < 3; c++) step[c] += weight * moved[3 * other + c]; total += weight;
      }
      const share = 1 - Math.min(1, Math.max(0, (away - 1.5) / (REACH - 1.5)));   // in full round the bones, not at all four centimetres from them
      for (let c = 0; c < 3; c++) positions[k + c] += share * step[c] / total;
    }
    return `${pieces[0].members.length} bones as one piece and ${pieces.length - stem.length - 1} more, all at x${times}, moved by up to ${furthest.toFixed(1)} cm; the joints, up to ${gap.toFixed(2)} cm apart, brought together`;
  };
}

/* MakeHuman's lips stand a few millimetres apart, and the teeth show in the gap as a broken line. The lips are closed:
   along the line where the outer lip turns into the lining of the mouth, the upper and lower edges meet halfway, and
   the skin around follows by less and less. Returns a line for the log. */
export function closeLips(skin, weights, lining) {
  const count = skin.positions.length / 3, lip = new Float32Array(count);
  for (const [bone, list] of Object.entries(weights)) if (/^oris/.test(bone)) for (const [vertex, weight] of list) lip[vertex] += weight;
  const neighbours = Array.from({ length: count }, () => new Set());
  for (let t = 0; t < skin.indices.length; t += 3) for (const [a, b] of [[0, 1], [1, 2], [2, 0]]) { neighbours[skin.indices[t + a]].add(skin.indices[t + b]); neighbours[skin.indices[t + b]].add(skin.indices[t + a]); }
  const edge = [];
  for (let v = 0; v < count; v++) if (!lining[v] && lip[v] > 0.3 && [...neighbours[v]].some(w => lining[w])) edge.push(v);
  if (edge.length < 8) throw new Error('no lip line found on the skin');
  const middle = edge.reduce((sum, v) => sum + skin.positions[3 * v + 1], 0) / edge.length;
  const upper = edge.filter(v => skin.positions[3 * v + 1] > middle), lower = edge.filter(v => skin.positions[3 * v + 1] <= middle);
  let move = new Float32Array(count), widest = 0;
  const fixed = new Uint8Array(count);
  for (const [mine, others] of [[upper, lower], [lower, upper]]) for (const v of mine) {
    let nearest = -1;
    for (const w of others) if (nearest < 0 || Math.abs(skin.positions[3 * w] - skin.positions[3 * v]) < Math.abs(skin.positions[3 * nearest] - skin.positions[3 * v])) nearest = w;
    const gap = skin.positions[3 * nearest + 1] - skin.positions[3 * v + 1];
    if (Math.abs(skin.positions[3 * nearest] - skin.positions[3 * v]) > 0.6 || (mine === upper ? gap > 0 : gap < 0)) continue;   // the corner of the mouth, or already met
    move[v] = gap / 2; fixed[v] = 1; widest = Math.max(widest, Math.abs(gap));
  }
  /* the skin around follows: each ring of neighbours by the average of what moved beside it, fading over four rings */
  for (let ring = 0; ring < 4; ring++) {
    const next = Float32Array.from(move);
    for (let v = 0; v < count; v++) {
      if (fixed[v]) continue;
      let sum = 0, n = 0;
      for (const w of neighbours[v]) { sum += move[w]; n++; }
      if (n) next[v] = 0.7 * sum / n;
    }
    move = next;
  }
  for (let v = 0; v < count; v++) skin.positions[3 * v + 1] += move[v];
  return `${upper.length + lower.length} vertices along the lip line, up to ${widest.toFixed(2)} cm apart`;
}

/* how far each vertex belongs to the head, a hand or a foot (0 to 1), from MakeHuman's skin weights: these fade over
   the neck, wrist and ankle */
function ownShare(body, segment) {
  const END = /^(head|jaw|eye|tongue|levator|oculi|orbicularis|oris|risorius|special|temporalis|wrist|finger|metacarpal|foot|toe)/;
  const ends = new Float32Array(body.count), total = new Float32Array(body.count);
  const isEnd = name => END.test(name) || (body.bones[name].parent ? isEnd(body.bones[name].parent) : false);
  for (const [bone, list] of Object.entries(body.weights)) { const end = isEnd(bone); for (const [vertex, weight] of list) { total[vertex] += weight; if (end) ends[vertex] += weight; } }
  return ends.map((value, v) => (total[v] ? value / total[v] : 0));
}
const endOf = segment => (/^(hand|foot)/.test(segment) ? segment : /^(lowerForeArm|foreArm)/.test(segment) ? 'hand' + segment.at(-1) : /^(lowerShin|shin)/.test(segment) ? 'foot' + segment.at(-1) : 'head');

/**
 * Lays the MakeHuman mesh onto a body's skin: posed to its skeleton, then drawn onto its skin surface, so every vertex
 * marks a known spot on that body. sourceTargets: the morph targets nearest the body. apart: see drawOnto.
 * Returns { named, skin, target (the body's landmarks), like (MakeHuman in that shape, at rest), posed, lining (1 where
 * a vertex lines the mouth or an eye socket), onSkin: { positions, matched } }.
 */
export function layMakeHumanOnto(structures, folder, sourceTargets, log = console.log, { apart = () => false } = {}) {
  const named = (layer, name, { optional = false } = {}) => {
    const found = structures.find(structure => structure.layer === layer && structure.name === name);
    if (!found && optional) return null;
    if (!found) throw new Error(`no ${name} in the ${layer}`);
    return found.positions;
  };
  const skin = structures.find(structure => structure.layer === 'skin' && structure.name === 'Skin');
  const target = landmarks(named);
  const like = readMakeHuman(folder, sourceTargets);
  log('MakeHuman posed to the source skeleton:');
  const posed = poseMakeHuman(like, target, line => log(line));
  /* MakeHuman's skin runs on inside the head: a pouch behind each pair of eyelids, and the lining of the mouth. Those
     vertices are no part of anyone's outer skin, so they are neither drawn onto his nor used as marks. A vertex is one
     of them if a short step out along its normal is still inside the head. */
  const lining = new Uint8Array(like.count);
  {
    const rest = { positions: like.positions, indices: like.indices }, test = new InsideTest(rest, 0.25), normal = vertexNormals(rest);
    for (let v = 0; v < like.count; v++) if (posed.segment[v] === 'head' && test.inside(like.positions[3 * v] + 0.4 * normal[3 * v], like.positions[3 * v + 1] + 0.4 * normal[3 * v + 1], like.positions[3 * v + 2] + 0.4 * normal[3 * v + 2]) !== false) lining[v] = 1;
    log(`${lining.reduce((sum, value) => sum + value, 0)} vertices line the eye sockets and mouth`);
  }
  log('and drawn onto the source skin:');
  const onSkin = drawOnto({ positions: posed.positions, indices: like.indices }, skin, { free: v => !HAND_OR_FOOT.test(posed.segment[v]) && !lining[v], apart, log });
  return { named, skin, target, like, posed, lining, onSkin };
}
const HAND_OR_FOOT = /^(hand|foot)/;

/* The forearm is turned about its length toward the hand, the upper arm is not, and where MakeHuman's skin passes
   from one to the other at the elbow the two do not quite meet: a step of half a centimetre ran round each of her
   arms there, the forearm starting thicker than the arm above it. The skin that belongs to both (by MakeHuman's own
   skin weights), and two rings of vertices either side, is evened: each vertex toward the middle of its neighbours.
   Returns how many vertices and the furthest any moved (cm). */
function evenElbows(mesh, weights) {
  const count = mesh.positions.length / 3, upper = new Float32Array(count), lower = new Float32Array(count);
  for (const [bone, list] of Object.entries(weights)) { const into = /^upperarm/.test(bone) ? upper : /^lowerarm/.test(bone) ? lower : null; if (into) for (const [vertex, weight] of list) into[vertex] += weight; }
  const neighbours = Array.from({ length: count }, () => new Set());
  for (let t = 0; t < mesh.indices.length; t += 3) for (let k = 0; k < 3; k++) { neighbours[mesh.indices[t + k]].add(mesh.indices[t + (k + 1) % 3]); neighbours[mesh.indices[t + k]].add(mesh.indices[t + (k + 2) % 3]); }
  let chosen = new Set(); for (let v = 0; v < count; v++) if (upper[v] > 0.05 && lower[v] > 0.05) chosen.add(v);
  if (!chosen.size) throw new Error('no skin shared by the upper arm and the forearm');
  for (let ring = 0; ring < 2; ring++) { const wider = new Set(chosen); for (const v of chosen) for (const w of neighbours[v]) wider.add(w); chosen = wider; }
  const p = mesh.positions, was = p.slice();
  for (let pass = 0; pass < 8; pass++) {
    const next = [];
    for (const v of chosen) { const middle = [0, 0, 0]; for (const w of neighbours[v]) for (let c = 0; c < 3; c++) middle[c] += p[3 * w + c] / neighbours[v].size; next.push([v, middle]); }
    for (const [v, middle] of next) for (let c = 0; c < 3; c++) p[3 * v + c] += 0.5 * (middle[c] - p[3 * v + c]);
  }
  let furthest = 0; for (const v of chosen) furthest = Math.max(furthest, Math.hypot(p[3 * v] - was[3 * v], p[3 * v + 1] - was[3 * v + 1], p[3 * v + 2] - was[3 * v + 2]));
  return `${chosen.size} vertices, by up to ${furthest.toFixed(2)} cm`;
}

/* MakeHuman's arms are modelled held out, and brought down to a body's side the skin of the armpit folds into a slit:
   a pocket under a centimetre wide running a hand's breadth up into the shoulder, its mouth a notch seen from behind.
   On the source body the slit is drawn shut onto his skin, but the new body's is its own shape and keeps it. An arm
   at the side lies against the chest: where skin of the upper arm or shoulder faces other skin
   across a narrow gap, each comes half way to the other, in full under CLOSED cm apart and not at all over OPEN, so
   the arm and the chest part smoothly below the armpit. Returns how many vertices moved and the furthest (cm). */
function closeArmpits(mesh, segment) {
  const CLOSED = 1.5, OPEN = 3, ofShoulder = v => /^(upperArm|clavicle)/.test(segment[v]);
  const closed = new Set();
  let count = 0, furthest = 0;
  for (let round = 0; round < 2; round++) {
    const normal = vertexNormals(mesh), surface = new Surface(mesh), grid = new PointGrid(mesh.positions, 1), p = mesh.positions, moves = [], across = [0, 0, 0];
    for (let v = 0; v < p.length / 3; v++) {
      const n = [normal[3 * v], normal[3 * v + 1], normal[3 * v + 2]];
      const distance = surface.nearestFacing(p[3 * v] + 0.05 * n[0], p[3 * v + 1] + 0.05 * n[1], p[3 * v + 2] + 0.05 * n[2], -n[0], -n[1], -n[2], 0.3, OPEN, across);
      if (distance === Infinity) continue;
      const ahead = (across[0] - p[3 * v]) * n[0] + (across[1] - p[3 * v + 1]) * n[1] + (across[2] - p[3 * v + 2]) * n[2];
      if (ahead < 0.6 * distance) continue;
      const [other] = grid.nearest(across[0], across[1], across[2], 2);
      if (other < 0 || !(ofShoulder(v) || ofShoulder(other))) continue;
      const t = Math.min(1, Math.max(0, (distance - CLOSED) / (OPEN - CLOSED))), share = 1 - t * t * (3 - 2 * t);
      moves.push([v, [0, 1, 2].map(c => share * 0.5 * (across[c] - p[3 * v + c]))]);
    }
    for (const [v, move] of moves) { for (let c = 0; c < 3; c++) p[3 * v + c] += move[c]; furthest = Math.max(furthest, Math.hypot(...move)); }
    count = Math.max(count, moves.length);
    for (const [v] of moves) closed.add(v);
  }
  /* Where the closed arm meets the back and the chest it leaves a sharp inward crease, which a body has as a soft
     fold. The skin within ROUND cm of what was closed is evened out, each vertex toward the middle of its
     neighbours, and only ever outward: a crease fills, and nothing sinks toward what lies under the skin. */
  {
    const ROUND = 4, p = mesh.positions, count = p.length / 3, shut = new PointGrid(Float32Array.from([...closed].flatMap(v => [p[3 * v], p[3 * v + 1], p[3 * v + 2]])), 1);
    const near = []; for (let v = 0; v < count; v++) if (shut.nearest(p[3 * v], p[3 * v + 1], p[3 * v + 2], ROUND)[0] >= 0) near.push(v);
    const neighbours = new Map(near.map(v => [v, new Set()]));
    for (let t = 0; t < mesh.indices.length; t += 3) for (let k = 0; k < 3; k++) { const v = mesh.indices[t + k]; if (neighbours.has(v)) { neighbours.get(v).add(mesh.indices[t + (k + 1) % 3]); neighbours.get(v).add(mesh.indices[t + (k + 2) % 3]); } }
    for (let pass = 0; pass < 12; pass++) {
      const normal = vertexNormals(mesh), next = [];
      for (const v of near) {
        const middle = [0, 0, 0], around = neighbours.get(v);
        for (const w of around) for (let c = 0; c < 3; c++) middle[c] += p[3 * w + c] / around.size;
        const out = (middle[0] - p[3 * v]) * normal[3 * v] + (middle[1] - p[3 * v + 1]) * normal[3 * v + 1] + (middle[2] - p[3 * v + 2]) * normal[3 * v + 2];
        if (out > 0) next.push([v, middle.map((value, c) => 0.5 * (value - p[3 * v + c]))]);
      }
      for (const [v, move] of next) for (let c = 0; c < 3; c++) p[3 * v + c] += move[c];
    }
  }
  return `${count} vertices of her upper arms and chest brought together, by up to ${furthest.toFixed(2)} cm`;
}

/**
 * structures: the source body, [{ name, layer, positions, indices }], positions changed in place; its 'Skin' takes the
 *   new skin's positions and indices
 * folder: the MakeHuman files; sourceTargets: the morph targets nearest the source body; targets: the new body's
 * apart(x, y, z): true where the source skin covers something the new body has not (see drawOnto)
 * sizes: { hand, foot }, how many times larger the new body's hands and feet are drawn than the pose alone gives (poseOther)
 * Returns { segment: each new skin vertex's body segment, lining: 1 where it lines the mouth or an eye socket, breast: its
 *   share of the breast (0 to 1), rest: the new body's MakeHuman shape before it was posed (readMakeHuman) }
 */
export function transfer(structures, folder, sourceTargets, targets, { height = null, apart = () => false, sizes = {}, lengths = {}, bones: limbBones = null, log = console.log } = {}) {
  const { named, skin, target, like, posed, lining, onSkin } = layMakeHumanOnto(structures, folder, sourceTargets, log, { apart });
  const body = readMakeHuman(folder, targets);
  /* The new skin: his own skin, changed by what separates the two MakeHuman shapes in this pose, so the pose's own
     flaws (a twisted forearm, a trunk a little too narrow), which both shapes share, cancel. The head, hands and feet
     are MakeHuman's own: his face would stay his under the change, and his fingers were not drawn onto. There, only
     the average of that correction around the neck, wrist or ankle is kept, so they sit right on the body. */
  const there = posed.poseOther(body, sizes, lengths), fresh = new Float32Array(there.positions.length);
  const own = ownShare(body, posed.segment);
  const ends = {};
  for (let v = 0; v < body.count; v++) {
    if (own[v] < 0.15 || own[v] > 0.85) continue;
    const end = (ends[endOf(posed.segment[v])] ||= [0, 0, 0, 0]);
    for (let c = 0; c < 3; c++) end[c] += onSkin.positions[3 * v + c] - posed.positions[3 * v + c];
    end[3]++;
  }
  for (let v = 0; v < body.count; v++) {
    const end = ends[endOf(posed.segment[v])];
    for (let c = 0; c < 3; c++) {
      const correction = onSkin.positions[3 * v + c] - posed.positions[3 * v + c];
      fresh[3 * v + c] = there.positions[3 * v + c] + (1 - own[v]) * correction + own[v] * (end ? end[c] / end[3] : correction);
    }
  }
  log(`armpits closed: ${closeArmpits({ positions: fresh, indices: body.indices }, posed.segment)}`);
  log(`elbows evened: ${evenElbows({ positions: fresh, indices: body.indices }, body.weights)}`);
  log(`lips closed: ${closeLips({ positions: fresh, indices: body.indices }, body.weights, lining)}`);
  /* MakeHuman's mouth is a pocket nine centimetres deep, drawn for a mouth that opens wide: posed on this head it ran
     back through the first neck vertebrae, up through the palate and down through the chin. Behind closed lips it is
     made shallow: the lining of the mouth (not of the eye sockets, which lie above it) comes forward to SHALLOW of its
     depth behind the lips, and half as far above and below the lip line. */
  {
    /* The lining of the mouth alone: the folds of the ears and the nostrils are lined too, and drawn forward with the
       mouth they stood out of the cheek as a strip from the ear to the lips. The mouth's lining is the one piece of
       lining, joined edge to edge, that holds the deepest lined point on the midline below the nose. */
    const SHALLOW = 0.3, eyes = there.place('eye.L', body.bones['eye.L'].head)[1];
    let deep = -1;
    for (let v = 0; v < body.count; v++) if (lining[v] && posed.segment[v] === 'head' && fresh[3 * v + 1] < eyes - 4 && Math.abs(fresh[3 * v]) < 1.5 && (deep < 0 || fresh[3 * v + 2] < fresh[3 * deep + 2])) deep = v;
    if (deep < 0) throw new Error('no lining of the mouth found');
    const beside = new Map();
    for (let t = 0; t < body.indices.length; t += 3) for (let k = 0; k < 3; k++) { const a = body.indices[t + k], b = body.indices[t + (k + 1) % 3]; if (!lining[a] || !lining[b]) continue; (beside.get(a) || beside.set(a, []).get(a)).push(b); (beside.get(b) || beside.set(b, []).get(b)).push(a); }
    const reached = new Set([deep]), mouth = [deep];
    for (let i = 0; i < mouth.length; i++) for (const w of beside.get(mouth[i]) || []) if (!reached.has(w)) { reached.add(w); mouth.push(w); }
    const front = mouth.reduce((most, v) => Math.max(most, fresh[3 * v + 2]), -Infinity), atLips = mouth.filter(v => fresh[3 * v + 2] > front - 0.5), line = atLips.reduce((sum, v) => sum + fresh[3 * v + 1], 0) / atLips.length;
    /* Each lining vertex is drawn toward the middle of the lips by its depth: not at all at the lips, where the lining
       meets their skin, and to SHALLOW of its distance at the back. Drawn straight forward instead, the lining at the
       back corners of the mouth came out through the cheeks (the cheek lies further back than the lips), and squeezed
       toward the lip line it showed between the lips. */
    const middle = [0, line, front], deepest = mouth.reduce((least, v) => Math.min(least, fresh[3 * v + 2]), Infinity);
    for (const v of mouth) {
      const t = Math.min(1, (front - fresh[3 * v + 2]) / (front - deepest)), share = 1 - (1 - SHALLOW) * t * t * (3 - 2 * t);
      for (let c = 0; c < 3; c++) fresh[3 * v + c] = middle[c] + (fresh[3 * v + c] - middle[c]) * share;
    }
    log(`mouth made shallow: ${mouth.length} lining vertices drawn toward the lips, from ${(front - deepest).toFixed(1)} to ${((front - deepest) * SHALLOW).toFixed(1)} cm deep`);
  }

  /* ---------- the pairs: each vertex's place on the source skin, to its place on the new skin ---------- */
  const from = [], to = [];
  const breast = new Float32Array(body.count);
  for (const side of ['L', 'R']) for (const [vertex, weight] of body.weights[`breast.${side}`] || []) breast[vertex] += weight;
  const taken = new Set();
  let skinPairs = 0, move = 0;
  for (let v = 0; v < body.count; v++) {
    if (HAND_OR_FOOT.test(posed.segment[v]) || lining[v] || breast[v] > 0.2) continue;
    const a = [onSkin.positions[3 * v], onSkin.positions[3 * v + 1], onSkin.positions[3 * v + 2]];
    const key = a.map(value => Math.floor(value / (posed.segment[v] === 'head' ? 1.2 : 2.4))).join(',');
    if (taken.has(key)) continue;
    taken.add(key);
    const b = [fresh[3 * v], fresh[3 * v + 1], fresh[3 * v + 2]];
    from.push(...a); to.push(...b); skinPairs++; move += Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
  }
  /* his eyes onto MakeHuman's, so they sit in its eyelids */
  for (const side of ['L', 'R']) { from.push(...target['eye' + side]); to.push(...there.place(`eye.${side}`, body.bones[`eye.${side}`].head).map((value, c) => value + ends.head[c] / ends.head[3])); }
  /* the hands and feet, joint by joint: the bones' ends onto MakeHuman's joints */
  const joints = withDepth(handAndFootPairs(named, target, body.bones, landmarksOf(body), there.place));
  for (const [a, b] of joints) { from.push(...a); to.push(...b); }
  log(`${skinPairs} skin points move by ${(move / skinPairs).toFixed(1)} cm on average; ${joints.length} hand and foot joints`);

  /* A bone does not stretch. A deformation through the skin alone follows the new skin, and where that skin is narrow
     or long or wide for the body under it, it took the bones with it: under her waist his lumbar vertebrae came out
     seven tenths as wide and sheared, their spines hanging a vertebra low; his breastbone a quarter longer; his thigh
     bones a fifth thicker; the sockets of his hips four centimetres further apart under her wide hips.
     So the deformation is made twice. The first, through the skin alone, says where each bone goes. Each of these
     bones then keeps its shape: it is placed where that deformation takes it, turned and sized as it is there on the
     whole, as one rigid piece; the breastbone, and the pelvis (the hip bones, the sacrum and what joins them), each as one piece; and
     each thigh bone is turned about the knee so its head sits in the socket of the pelvis as placed. The second
     deformation goes through the skin and through points of those bones as placed, so the muscles on a bone and the
     organs beside it go with it. (Not the skull, whose bones meet edge to edge all round and which the head's own fit
     places, nor the ribs, which bend; the hands and feet are fitted joint by joint below.) */
  const first = thinPlateSpline(Float64Array.from(from), Float64Array.from(to), 0.3);
  const ALONE = /vertebra$|^Atlas$|^Axis$|^(Left|Right) (femur|tibia|fibula|patella|humerus|radius|ulna|clavicle|scapula)$/, STERNUM = /^Manubrium$|^Body of sternum$|^Xiphoid process$/;
  const PELVIS = /^(Left|Right) hip bone$|^Sacrum$|^Pubic symphysis$|^Interpubic disc$|^(Left|Right) triradiate cartilage$|^Coccyx$|^Sacrococcygeal symphysis$/;
  /* a bone's joint cartilage, where it is a structure of its own, is one piece with it */
  const coated = structure => [structure, ...bones.filter(other => new RegExp(`^${structure.name.split(' ')[0]} articular cartilage of ${structure.name.split(' ')[1]}\\b`).test(other.name))];
  const bones = structures.filter(structure => structure.layer === 'skeleton');
  /* the three parts of the breastbone are one piece too: fitted each on its own, the stretched body of the sternum came
     out shorter and left half a centimetre between it and the xiphoid */
  const pieces = [...bones.filter(structure => ALONE.test(structure.name)).map(coated), bones.filter(structure => STERNUM.test(structure.name)), bones.filter(structure => PELVIS.test(structure.name))];
  if (pieces.at(-2).length !== 3) throw new Error('expected the three parts of the breastbone');
  if (pieces.at(-1).length < 3) throw new Error('no pelvis found among the bones');
  const then = (A, B) => { const at = point => applyAffine(B, ...applyAffine(A, ...point)), o = at([0, 0, 0]); return Float64Array.from([...[[1, 0, 0], [0, 1, 0], [0, 0, 1]].flatMap(axis => at(axis).map((value, c) => value - o[c])), ...o]); };
  const placed = pieces.map(members => {
    const was = Float32Array.from(members.flatMap(structure => Array.from(structure.positions))), there = Float32Array.from(first.all(was));
    return { members, was, fit: fitSimilarity(was, there) };
  });
  {
    /* the thigh bones into their sockets: the middle of the head of each, as the pelvis carries it and as the femur does */
    const pelvis = placed.at(-1), moved = [];
    for (const side of ['Left', 'Right']) {
      const femur = placed.find(({ members }) => members[0].name === `${side} femur`);
      if (!femur) throw new Error(`no ${side.toLowerCase()} femur`);
      const p = femur.was, count = p.length / 3, top = Math.max(...Array.from({ length: count }, (_, v) => p[3 * v + 1])), low = Math.min(...Array.from({ length: count }, (_, v) => p[3 * v + 1]));
      const mean = keep => { const sum = [0, 0, 0]; let n = 0; for (let v = 0; v < count; v++) if (keep(p[3 * v], p[3 * v + 1], p[3 * v + 2])) { for (let c = 0; c < 3; c++) sum[c] += p[3 * v + c]; n++; } return sum.map(value => value / n); };
      /* the head: what of the bone's top five centimetres lies nearest the midline, within a head's width of its inmost point */
      let inmost = Infinity; for (let v = 0; v < count; v++) if (p[3 * v + 1] > top - 5) inmost = Math.min(inmost, Math.abs(p[3 * v]));
      const head = mean((x, y) => y > top - 5.5 && Math.abs(x) < inmost + 4.6), knee = mean((x, y) => y < low + 3);
      const k = applyAffine(femur.fit, ...knee), h = applyAffine(femur.fit, ...head), t = applyAffine(pelvis.fit, ...head);
      const u = h.map((value, c) => value - k[c]), w = t.map((value, c) => value - k[c]), lu = Math.hypot(...u), lw = Math.hypot(...w), a = u.map(value => value / lu), b = w.map(value => value / lw);
      const axis = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], sin = Math.hypot(...axis), cos = a[0] * b[0] + a[1] * b[1] + a[2] * b[2], n = sin > 1e-9 ? axis.map(value => value / sin) : [1, 0, 0];
      /* Rodrigues: turn about n through the angle from a to b, sized lw / lu, about the knee */
      const turn = point => { const d = point.map((value, c) => value - k[c]), dot = n[0] * d[0] + n[1] * d[1] + n[2] * d[2], cross = [n[1] * d[2] - n[2] * d[1], n[2] * d[0] - n[0] * d[2], n[0] * d[1] - n[1] * d[0]]; return d.map((value, c) => k[c] + lw / lu * (value * cos + cross[c] * sin + n[c] * dot * (1 - cos))); };
      const o = turn([0, 0, 0]), about = Float64Array.from([...[[1, 0, 0], [0, 1, 0], [0, 0, 1]].flatMap(e => turn(e).map((value, c) => value - o[c])), ...o]);
      femur.fit = then(femur.fit, about);
      moved.push(`${side.toLowerCase()} ${Math.hypot(...t.map((value, c) => value - h[c])).toFixed(1)} cm`);
    }
    log(`the heads of the thigh bones brought into the sockets of the pelvis: ${moved.join(', ')}`);
  }
  if (process.env.BODY_SITE === 'v2') log(`bones settled at their joints: ${settleJoints(placed)}`);
  /* points of each piece, about a centimetre and a half apart, for the deformation to pass through */
  let through = 0;
  for (const { was, fit } of placed) {
    const taken = new Set();
    for (let k = 0; k < was.length; k += 3) {
      const key = `${Math.floor(was[k] / 1.5)},${Math.floor(was[k + 1] / 1.5)},${Math.floor(was[k + 2] / 1.5)}`;
      if (taken.has(key)) continue;
      taken.add(key);
      from.push(was[k], was[k + 1], was[k + 2]); to.push(...applyAffine(fit, was[k], was[k + 1], was[k + 2])); through++;
    }
  }
  const limbs = ['Left', 'Right'].flatMap(side => Object.entries(limbBones ?? {}).map(([limb, times]) => [`${side.toLowerCase()} ${limb}`, keepLimb(structures.filter(structure => structure !== skin), side, limb, times)]));   // his bones as they are now, before anything is moved
  const spline = thinPlateSpline(Float64Array.from(from), Float64Array.from(to), 0.3);
  const inside = structures.filter(structure => structure !== skin), all = new Float64Array(inside.reduce((sum, { positions }) => sum + positions.length, 0));
  inside.reduce((from, { positions }) => { all.set(positions, from); return from + positions.length; }, 0);
  const moved = spline.all(all);
  let most = 0, at = 0;
  for (const structure of inside) {
    const p = structure.positions, q = moved.subarray(at, at += p.length);
    for (let k = 0; k < p.length; k += 3) most = Math.max(most, Math.hypot(q[k] - p[k], q[k + 1] - p[k + 1], q[k + 2] - p[k + 2]));
    p.set(q);
  }
  log(`everything inside moved by up to ${most.toFixed(1)} cm`);
  {
    let furthest = 0;
    for (const { members, was, fit } of placed) {
      let at = 0;
      for (const structure of members) { const p = structure.positions; for (let k = 0; k < p.length; k += 3, at += 3) { const q = applyAffine(fit, was[at], was[at + 1], was[at + 2]); furthest = Math.max(furthest, Math.hypot(q[0] - p[k], q[1] - p[k + 1], q[2] - p[k + 2])); p[k] = q[0]; p[k + 1] = q[1]; p[k + 2] = q[2]; } }
    }
    const sizes = placed.map(({ fit }) => sizeOf(fit));
    log(`${placed.length} pieces of the skeleton kept their shape (the pelvis sized x${sizes.at(-1).toFixed(2)}, the rest x${Math.min(...sizes.slice(0, -1)).toFixed(2)} to x${Math.max(...sizes.slice(0, -1)).toFixed(2)}); the deformation passes through ${through} of their points and leaves them within ${furthest.toFixed(1)} cm`);
  }
  skin.positions = fresh; skin.indices = body.indices;
  log(`hands and feet fitted joint by joint: ${fitHandsAndFeet(structures.filter(structure => structure !== skin), named, landmarks(named), body.bones, landmarksOf(body), there.place)}`);
  for (const [limb, keep] of limbs) log(`  ${limb}: ${keep(skin)}`);
  const globes = [];
  /* each eyeball goes exactly into MakeHuman's eye: centred where its eye sits and sized to lie just under its lids */
  for (const [side, word] of [['L', 'Left'], ['R', 'Right']]) {
    const centre = there.place(`eye.${side}`, body.bones[`eye.${side}`].head).map((value, c) => value + ends.head[c] / ends.head[3]);
    const lids = [];
    for (const bone of [`orbicularis03.${side}`, `orbicularis04.${side}`]) for (const [v, weight] of body.weights[bone]) if (weight > 0.5 && !lining[v]) lids.push(Math.hypot(fresh[3 * v] - centre[0], fresh[3 * v + 1] - centre[1], fresh[3 * v + 2] - centre[2]));
    lids.sort((a, b) => a - b);
    /* his eyeball: the middle of the white of the eye, and half its width and height (front to back it carries the
       stump of the optic nerve) */
    const sclera = named('organs', `${word} sclera`), low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity];
    for (let k = 0; k < sclera.length; k++) { low[k % 3] = Math.min(low[k % 3], sclera[k]); high[k % 3] = Math.max(high[k % 3], sclera[k]); }
    const from = low.map((value, c) => (value + high[c]) / 2), radius = (high[0] - low[0] + high[1] - low[1]) / 4;
    const factor = (lids[Math.floor(0.1 * lids.length)] - (process.env.BODY_SITE === 'v2' ? 0.13 : 0.07)) / radius;   // v2 leaves room for the lids' own muscle and plates
    let parts = 0;
    const move = p => [0, 1, 2].map(c => centre[c] + factor * (p[c] - from[c]));
    for (const structure of structures) {
      if (structure === skin || structure.layer === 'skeleton') continue;
      const p = structure.positions;
      if (isGlobe(structure)) {
        if (!new RegExp(`\\b${word}\\b`, 'i').test(structure.name)) continue;
        for (let k = 0; k < p.length; k += 3) p.set(move([p[k], p[k + 1], p[k + 2]]), k);
        parts++;
        continue;
      }
      /* what is fixed to the eyeball goes with it (the muscles that turn it, the optic nerve, its vessels): in full at
         the eyeball's surface, less and less toward the back of the socket, where they are fixed to bone */
      for (let k = 0; k < p.length; k += 3) {
        const point = [p[k], p[k + 1], p[k + 2]], away = Math.hypot(point[0] - from[0], point[1] - from[1], point[2] - from[2]);
        if (away > 2.8 * radius) continue;
        const t = Math.min(1, Math.max(0, (away - 1.1 * radius) / (1.7 * radius))), share = 1 - t * t * (3 - 2 * t), to = move(point);
        for (let c = 0; c < 3; c++) p[k + c] += share * (to[c] - point[c]);
      }
    }
    globes.push({ side: word.toLowerCase(), centre, radius: factor * radius });
    log(`${word.toLowerCase()} eye: ${parts} parts moved ${Math.hypot(centre[0] - from[0], centre[1] - from[1], centre[2] - from[2]).toFixed(2)} cm into the lids, sized ×${factor.toFixed(2)}`);
  }
  /* MakeHuman's fingers and toes are slender, and his bones, brought to her size, are a little thick for them. A
     crushed bone is the worse fault: the skin of her hands and feet rises over the bones where it must. */
  {
    const thinSkin = Uint8Array.from(posed.segment, name => (HAND_OR_FOOT.test(name) ? 1 : 0)), near = new PointGrid(fresh, 1);
    const bones = [];
    for (const structure of structures) {
      if (structure.layer !== 'skeleton') continue;
      const p = spread(structure.positions, 0.25);
      for (let k = 0; k < p.length; k += 3) { const [v] = near.nearest(p[k], p[k + 1], p[k + 2], 2.5); if (v >= 0 && thinSkin[v]) bones.push(p[k], p[k + 1], p[k + 2]); }
    }
    const rose = pushOutOver(skin, Float32Array.from(bones), { fixed: Array.from(thinSkin, value => !value), gap: 0.12, spread: 0.9, rounds: 3, smoothing: 1 });
    log(`the skin of her hands and feet raised over the bones by up to ${rose.toFixed(2)} cm`);
  }
  /* Her lips lie closer to her jaws than his to his, and his front teeth came out through them; the tip of her nose was
     a little small for his cartilages. Teeth and cartilage keep their shapes, and the skin of the lower face rises over
     them. Only the skin that faces out: the lining of the mouth, nearer the teeth, follows the lips. */
  {
    const kept = Array.from({ length: body.count }, (_, v) => v).filter(v => posed.segment[v] === 'head' && !lining[v]), at = new Map(kept.map((v, i) => [v, i])), indices = [];
    for (let t = 0; t < body.indices.length; t += 3) { const corners = [0, 1, 2].map(c => at.get(body.indices[t + c])); if (corners.every(corner => corner !== undefined)) indices.push(...corners); }
    const face = { positions: Float32Array.from(kept.flatMap(v => [fresh[3 * v], fresh[3 * v + 1], fresh[3 * v + 2]])), indices: Uint32Array.from(indices) }, before = face.positions.slice();
    const lids = there.place('eye.L', body.bones['eye.L'].head)[1] - 1.2, points = pattern => spread(Float32Array.from(structures.filter(structure => structure.layer === 'skeleton' && pattern.test(structure.name)).flatMap(structure => Array.from(structure.positions))), 0.15);
    const fixed = Array.from(kept, v => fresh[3 * v + 1] > lids);
    const lips = pushOutOver(face, points(/\btooth$/), { fixed, gap: 0.55, spread: 1.6, rounds: 3, smoothing: 4 }), nose = pushOutOver(face, points(/(alar|lateral nasal|septal nasal) cartilage$/i), { fixed, gap: 0.1, spread: 0.8, rounds: 2, smoothing: 2 });
    let move = new Float32Array(3 * body.count);
    kept.forEach((v, i) => { for (let c = 0; c < 3; c++) { move[3 * v + c] = face.positions[3 * i + c] - before[3 * i + c]; } });
    const neighbours = new Map();
    for (let t = 0; t < body.indices.length; t += 3) for (let c = 0; c < 3; c++) { const v = body.indices[t + c]; if (!lining[v]) continue; if (!neighbours.has(v)) neighbours.set(v, new Set()); neighbours.get(v).add(body.indices[t + (c + 1) % 3]).add(body.indices[t + (c + 2) % 3]); }
    for (let ring = 0; ring < 8; ring++) { const next = move.slice(); for (const [v, beside] of neighbours) for (let c = 0; c < 3; c++) { let sum = 0; for (const w of beside) sum += move[3 * w + c]; next[3 * v + c] = 0.85 * sum / beside.size; } move = next; }
    for (let k = 0; k < move.length; k++) fresh[k] += move[k];
    log(`her lips raised over the teeth by up to ${lips.toFixed(2)} cm, her nose over its cartilages by up to ${nose.toFixed(2)} cm`);
  }
  /* the fingers and toes, by MakeHuman's skin weights: all bone under a millimetre or two of skin (the palm and the
     arch of the foot have flesh over their bones like the rest of the body) */
  const digits = new Uint8Array(body.count);
  {
    const share = new Float32Array(body.count), total = new Float32Array(body.count);
    for (const [bone, list] of Object.entries(body.weights)) for (const [vertex, weight] of list) { total[vertex] += weight; if (/^(finger|toe)/.test(bone)) share[vertex] += weight; }
    for (let v = 0; v < body.count; v++) digits[v] = total[v] && share[v] / total[v] > 0.5 ? 1 : 0;
  }
  const lidParts = structures.filter(structure => LID.test(structure.name)), asCarried = lidParts.map(structure => structure.positions.slice());
  log(`kept under the skin: ${keepUnder(skin, structures.filter(structure => structure !== skin && !isGlobe(structure)), { lining, thin: digits })}`);
  for (const globe of globes) log(`${globe.side} eyelids: ${layLids(skin, lining, globe, lidParts, asCarried)}`);
  if (height) {
    /* standing on the floor: the new skin's soles came out a few millimetres under it */
    const top = fresh.reduce((most, value, k) => (k % 3 === 1 ? Math.max(most, value) : most), -Infinity), sole = fresh.reduce((least, value, k) => (k % 3 === 1 ? Math.min(least, value) : least), Infinity);
    const factor = height / (top - sole);
    for (const structure of structures) for (let k = 0; k < structure.positions.length; k++) structure.positions[k] = (k % 3 === 1 ? structure.positions[k] - sole : structure.positions[k]) * factor;
    log(`raised ${(-sole).toFixed(2)} cm onto the floor and scaled by ${factor.toFixed(3)} to stand ${height} cm tall`);
  }
  return { segment: posed.segment, lining, breast, rest: body };
}
