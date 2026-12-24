// The site the tests are run against: site/body, or the one BODY_SITE names (BODY_SITE=v2 for site/v2, v3 for site/v3).
import { readFileSync } from 'node:fs';

export const SITE = new URL(`../../site/${process.env.BODY_SITE || 'body'}/`, import.meta.url);
/* 1, 2 or 3: they show the same things, and differ in where the bodies come from */
export const VERSION = Number(process.env.BODY_SITE?.slice(1) || 1);
/* what the page calls itself, and where it is published */
export const NAME = VERSION === 3 ? 'Opus 5.6 Anatomy' : 'Human Anatomy';
export const ADDRESS = VERSION === 3 ? 'https://wooten-labs.com/opus56-anatomy/' : 'https://anatomy.wooten-labs.com/';
const load = file => import(new URL(file, SITE).href);
export const { ENTRIES, TOUR, SHOWN_WHEN_CHOSEN } = await load('parts.mjs');
export const { REGIONS, DETAILS } = await load('closeups.mjs');
export const { STORIES } = await load('stories.mjs');
export const { MOTIONS } = await load('motions.mjs');
export const { NARRATION } = await load('narration.mjs');
/* the lines that have words on the page and no recording yet */
export const SILENT = JSON.parse(readFileSync(new URL('audio/manifest.json', SITE), 'utf8')).silent ?? [];
