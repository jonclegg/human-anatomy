// The site the tests are run against: site/body, or the one BODY_SITE names (BODY_SITE=v2 for site/v2).
import { readFileSync } from 'node:fs';

export const SITE = new URL(`../../site/${process.env.BODY_SITE || 'body'}/`, import.meta.url);
const load = file => import(new URL(file, SITE).href);
export const { ENTRIES, TOUR, SHOWN_WHEN_CHOSEN } = await load('parts.mjs');
export const { REGIONS, DETAILS } = await load('closeups.mjs');
export const { STORIES } = await load('stories.mjs');
export const { MOTIONS } = await load('motions.mjs');
export const { NARRATION } = await load('narration.mjs');
/* the lines that have words on the page and no recording yet */
export const SILENT = JSON.parse(readFileSync(new URL('audio/manifest.json', SITE), 'utf8')).silent ?? [];
