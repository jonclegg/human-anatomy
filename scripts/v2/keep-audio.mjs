// Gives site/v2 the recorded narration of site/body whose words are the same in both, and lists it in audio/manifest.json.
// A line that was rewritten for v2 has no clip until BODY_SITE=v2 scripts/body/make-audio.mjs records it (which costs money); the page
// shows its words and keeps its place in the story without a voice.
// The manifest names those lines under `silent`.
// Usage: node scripts/v2/keep-audio.mjs
import { createHash } from 'node:crypto';
import { copyFileSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { NARRATION, VOICE } from '../../site/v2/narration.mjs';
import { REGIONS, ALL } from '../../site/v2/closeups.mjs';
import { TOUR } from '../../site/v2/parts.mjs';
import { STORIES } from '../../site/v2/stories.mjs';

const from = new URL('../../site/body/audio/', import.meta.url), to = new URL('../../site/v2/audio/', import.meta.url);
const recorded = JSON.parse(readFileSync(new URL('manifest.json', from), 'utf8')), narration = {}, silent = [];
const lines = { ...NARRATION };
for (const [region, story] of Object.entries(STORIES)) story.forEach((step, k) => { lines[`story:${region}:${k}`] = step.say; });
for (const key of [...Object.values(REGIONS).flatMap(region => region.parts), ...TOUR.map(([key]) => key)]) lines[`entry:${key}`] ||= `${ALL[key].name}. ${ALL[key].what} ${ALL[key].does}`;

rmSync(to, { recursive: true, force: true }); mkdirSync(to, { recursive: true });
copyFileSync(new URL(recorded.music, from), new URL(recorded.music, to));
for (const [key, text] of Object.entries(lines)) {
  const clip = recorded.narration[key], hash = createHash('sha256').update(`${VOICE.model}|${VOICE.name}|${VOICE.style}|${text}`).digest('hex').slice(0, 10);
  if (clip?.hash !== hash) { silent.push(key); continue; }
  narration[key] = clip; copyFileSync(new URL(clip.file, from), new URL(clip.file, to));
}
writeFileSync(new URL('manifest.json', to), JSON.stringify({ voice: recorded.voice, music: recorded.music, narration, silent }, null, 1));
console.log(`${Object.keys(narration).length} clips kept; ${silent.length} lines without a voice:\n${silent.join('\n')}`);
