import { test, expect } from '@playwright/test';
import { VERSION, NAME, ENTRIES, SHOWN_WHEN_CHOSEN, REGIONS, DETAILS, STORIES, MOTIONS, NARRATION, SILENT } from './site.mjs';

/* the tests turn the sound on: it plays, but silently, so a test run is never heard on the machine it runs on */
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () { this.muted = true; return play.call(this); };
    const connect = AudioNode.prototype.connect;
    AudioNode.prototype.connect = function (to, ...rest) { return to instanceof AudioDestinationNode ? to : connect.call(this, to, ...rest); };
  });
});
const settle = page => page.waitForFunction(() => !window.bodyModel.busy(), null, { timeout: 30_000 });
async function open(page, { sex = 'male', view } = {}) {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
  await page.goto(`/?sex=${sex}`);
  await page.waitForSelector('html[data-model-ready="true"]', { timeout: 60_000 });
  if (view) await page.locator(`#views [data-view="${view}"]`).click();
  await settle(page);
  return errors;
}
const model = (page, script, arg) => page.evaluate(script, arg);
const isPhone = page => page.viewportSize().width <= 820;
/* the stories listed on the home sheet; a phone has no sheet at home, so there they are in Contents */
const watchFromHome = async (page, id) => {
  if (!isPhone(page)) return page.locator(`#sheet [data-watch="${id}"]`).click();
  await page.locator('#contentsBtn').click();
  await page.locator(`#contents [data-watch="${id}"]`).click();
};
const desktopOnly = testInfo => test.skip(testInfo.project.name === 'iphone', 'desktop interaction');
/* straight to a region, which opens still */
async function openRegion(page, id, sex = 'male') {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(`/?sex=${sex}&closeup=${id}`);
  await page.waitForSelector('html[data-model-ready="true"]', { timeout: 60_000 });
  await model(page, () => window.bodyModel.ready());
  await settle(page);
  return errors;
}
const place = page => model(page, () => { const { region, view, selection, story, contents } = window.bodyModel.state; return { region, view, entry: selection?.entry ?? null, story: story ? story.kind : null, contents }; });

test.describe('loading', () => {
  test.use({ reducedMotion: 'reduce' });
  test('renders the body without errors, quickly, loading only the layers it shows', async ({ page }) => {
    const requested = [];
    page.on('request', request => { if (request.url().endsWith('.glb')) requested.push(request.url().split('/').slice(-2).join('/')); });
    const errors = await open(page);
    await expect(page.locator('#loading')).toHaveCount(0);
    expect(await page.evaluate(() => performance.getEntriesByName('body:first-frame')[0].startTime)).toBeLessThan(10_000);
    expect(await model(page, () => window.bodyModel.coverage())).toBeGreaterThan(0.03);
    expect(requested.sort()).toEqual(['male/clothing.glb', 'male/nerves.glb', 'male/organs.glb', 'male/skeleton.glb', 'male/skin.glb']);   // not muscles or vessels until asked
    expect(errors).toEqual([]);
  });

  test('an idle page does not keep redrawing', async ({ page }) => {
    await open(page);
    await page.waitForTimeout(1500);
    const before = await model(page, () => window.bodyModel.renders());
    await page.waitForTimeout(2000);
    expect(await model(page, () => window.bodyModel.renders())).toBe(before);
  });

  test('every view draws something and loads its layer on demand', async ({ page }) => {
    await open(page);
    for (const [view, layer] of [['skeleton', 'skeleton'], ['muscles', 'muscles'], ['organs', 'organs'], ['vessels', 'vessels'], ['nerves', 'nerves'], ['body', 'organs']]) {
      await page.locator(`#views [data-view="${view}"]`).click();
      await settle(page);
      expect(await model(page, () => window.bodyModel.loaded())).toContain(layer);
      expect(await model(page, () => window.bodyModel.coverage()), view).toBeGreaterThan(0.02);
    }
  });
});

test.describe('both bodies', () => {
  test.use({ reducedMotion: 'reduce' });
  test('the Female and Male switch swaps bodies, each with its own organs', async ({ page }) => {
    await open(page, { view: 'organs' });
    const male = await model(page, () => ({ parts: window.bodyModel.body().parts.length, entries: window.bodyModel.entries() }));
    expect(male.parts).toBeGreaterThan(2000);
    expect(male.entries).toEqual(expect.arrayContaining(['prostate', 'testis', 'heart', 'lungs']));
    expect(male.entries).not.toContain('uterus');
    await page.locator('#sexSwitch [data-sex="female"]').click();
    await settle(page);
    const female = await model(page, () => ({ sex: window.bodyModel.body().sex, parts: window.bodyModel.body().parts.length, entries: window.bodyModel.entries() }));
    expect(female.sex).toBe('female');
    expect(female.parts).toBeGreaterThan(2000);
    expect(female.entries).toEqual(expect.arrayContaining(['uterus', 'ovary', 'breast', 'heart', 'lungs']));
    expect(female.entries).not.toContain('prostate');
    await expect(page.locator('#sexSwitch [data-sex="female"]')).toHaveAttribute('aria-pressed', 'true');
    expect(await model(page, () => window.bodyModel.coverage())).toBeGreaterThan(0.02);
    // her callouts, not his: the labels are rebuilt for the new body
    await expect(page.locator('#labels .tag:not([hidden])').first()).toBeVisible();
    await expect(page.locator('#labels .tag', { hasText: 'Uterus' })).toHaveCount(1);
    await expect(page.locator('#labels .tag', { hasText: 'Prostate' })).toHaveCount(0);
  });

  test('a selected part carries over to its equivalent in the other body', async ({ page }) => {
    await open(page);
    await model(page, () => window.bodyModel.selectEntry('testis'));
    await page.locator('#sexSwitch [data-sex="female"]').click();
    await settle(page);
    await expect(page.locator('#sheetTitle')).toHaveText('Ovaries');
    await model(page, () => window.bodyModel.selectEntry('femur'));
    await page.locator('#sexSwitch [data-sex="male"]').click();
    await settle(page);
    await expect(page.locator('#sheetTitle')).toHaveText('Femur');
  });

  test('a part\'s sheet says where its shape comes from', async ({ page }) => {
    await open(page, { sex: 'female', view: 'skeleton' });
    await model(page, () => window.bodyModel.selectEntry('humerus'));
    await expect(page.locator('#sheet .source')).toContainText(VERSION === 3 ? 'shaped to the proportions' : 'Fitted');
    await model(page, () => window.bodyModel.selectEntry('uterus'));
    await expect(page.locator('#sheet .source')).toContainText(VERSION === 3 ? 'from anatomical descriptions' : 'Visible Human Female');
  });
});

test.describe('moving', () => {
  test.use({ reducedMotion: 'reduce' });
  test('the height ruler and the up and down keys move the view up and down the body', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    await open(page);
    const y = () => model(page, () => window.bodyModel.controls.target.y);
    const box = await page.locator('#heightRuler .scale').boundingBox();
    await page.mouse.click(box.x + box.width / 2, box.y + box.height * 0.1);
    expect(await y()).toBeGreaterThan(140);
    await page.mouse.click(box.x + box.width / 2, box.y + box.height * 0.9);
    expect(await y()).toBeLessThan(30);
    const before = await y();
    await page.locator('#scene').click({ position: { x: 5, y: 5 } });
    await page.keyboard.press('ArrowUp');
    expect(await y()).toBeGreaterThan(before);
  });
});

test.describe('clothing', () => {
  test.use({ reducedMotion: 'reduce' });
  for (const sex of ['male', 'female']) {
    test(`${sex}: the body opens clothed and solid, and has no switch to take the clothes off`, async ({ page }) => {
      await open(page, { sex });
      const skin = await model(page, () => window.bodyModel.findPart('Skin'));
      expect(await model(page, index => window.bodyModel.opacityOf(index), skin)).toBe(1);
      expect(await model(page, () => window.bodyModel.clothing())).toMatchObject({ shown: true, opacity: 1 });
      expect((await model(page, () => window.bodyModel.clothing())).triangles).toBeGreaterThan(500);   // modelled garments: his cut-off jeans are about 700 triangles
      if (sex === 'male' && VERSION !== 3) expect(await model(page, index => window.bodyModel.opacityOf(index), await model(page, () => window.bodyModel.findPart('Pubic hair')))).toBe(0);
      await page.locator('#contentsBtn').click();
      await expect(page.locator('[data-toggle="clothed"]')).toHaveCount(0);
    });
  }

  for (const [sex, entry] of [['male', 'penis'], ['female', 'uterus']]) {
    test(`${sex}: covered on first load, uncovered only by choosing a reproductive part`, async ({ page }) => {
      await open(page, { sex });
      expect(await model(page, () => window.bodyModel.clothing())).toMatchObject({ shown: true, opacity: 1 });
      for (const view of ['skeleton', 'organs', 'body']) {   // the clothes are the skin view's: gone under it, back on it
        await page.locator(`#views [data-view="${view}"]`).click();
        await settle(page);
        expect((await model(page, () => window.bodyModel.clothing())).shown, view).toBe(view === 'body');
      }
      await model(page, key => window.bodyModel.selectEntry(key), entry);
      expect((await model(page, () => window.bodyModel.clothing())).shown, `choosing ${entry}`).toBe(false);
      await model(page, () => window.bodyModel.selectEntry('heart'));
      expect((await model(page, () => window.bodyModel.clothing())).shown, 'choosing another part covers it again').toBe(true);
    });
  }

  test('every view under the skin has no clothes', async ({ page }) => {
    await open(page);
    for (const view of ['muscles', 'organs', 'vessels', 'nerves', 'skeleton']) {
      await page.locator(`#views [data-view="${view}"]`).click();
      await settle(page);
      expect(await model(page, () => window.bodyModel.clothing()), view).toMatchObject({ shown: false, opacity: 0 });
    }
  });
});

test.describe('parts', () => {
  test('every main part has a description, a misconception, measurements and an equivalent', () => {
    for (const [key, entry] of Object.entries(ENTRIES)) {
      expect(entry.name, key).toBeTruthy();
      expect(entry.what?.length, `${key} what`).toBeGreaterThan(40);
      expect(entry.does?.length, `${key} does`).toBeGreaterThan(30);
      expect(entry.bug?.length, `${key} misconception`).toBeGreaterThan(30);
      expect(entry.stats?.length, `${key} stats`).toBeGreaterThanOrEqual(3);
      expect(entry.other, `${key} other sex`).toBeTruthy();
    }
    expect(Object.keys(ENTRIES).length).toBeGreaterThanOrEqual(150);
  });

  test('the search goes straight to a part, and the trail leads back up', async ({ page }) => {
    await open(page, { sex: 'female' });
    await page.keyboard.press('/');
    await page.keyboard.type('cornea');
    await expect(page.locator('#found li').first()).toContainText('Cornea');
    await page.keyboard.press('Enter');
    await settle(page);
    expect(await place(page)).toMatchObject({ region: 'eye', entry: 'eyeCornea' });
    await expect(page.locator('#crumbs')).toHaveText('›Eye›Cornea');
    await page.locator('#crumbs [data-crumb]').click();
    expect(await place(page)).toMatchObject({ region: 'eye', entry: null });
    /* a main part, by its everyday name, from inside a region: out onto the whole body, in its layer */
    await page.locator('#find').fill('thigh bone');
    await page.keyboard.press('Enter');
    await settle(page);
    expect(await place(page)).toMatchObject({ region: null, view: 'skeleton', entry: 'femur' });
    await expect(page.locator('#crumbs')).toHaveText('›Skeleton›Femur');
    await page.locator('#crumbs [data-crumb]').click();
    expect(await place(page)).toMatchObject({ region: null, view: 'skeleton', entry: null });
    await expect(page.locator('#crumbs')).toHaveText('›Skeleton');
    /* a story, by what it shows */
    await page.locator('#find').fill('swallow');
    await expect(page.locator('#found li').first()).toContainText('How you swallow');
    await page.locator('#find').fill('zzzz');
    await expect(page.locator('#found')).toContainText('Nothing by that name');
  });
  test('every structure is named and can be found by the search', async ({ page }) => {
    await open(page);
    const names = await model(page, () => window.bodyModel.body().parts.map(part => part.name));
    expect(names.every(name => name && name.length > 2)).toBe(true);
    await page.locator('#find').fill('renal artery');
    await expect(page.locator('#found li').first()).toContainText(/renal artery/i);
    await page.keyboard.press('Enter');
    await settle(page);
    await expect(page.locator('#sheetTitle')).toContainText(/renal artery/i);
  });

  test('both bodies have more than 2,800 structures (2,900 in version 1), those version 1 took from Z-Anatomy among them', async ({ page }) => {
    for (const sex of ['male', 'female']) {
      await open(page, { sex });
      const found = await model(page, () => ({ count: window.bodyModel.body().parts.length, entries: window.bodyModel.entries() }));
      expect(found.count, sex).toBeGreaterThan(VERSION === 1 ? 2900 : 2800);
      expect(found.entries, sex).toEqual(expect.arrayContaining(['latissimusDorsi', 'rectusAbdominis', 'facialMuscles', 'thyroid', 'lymphNodes', 'legNerves', 'armNerves', 'brachialPlexus']));
    }
    await model(page, () => window.bodyModel.selectEntry('thyroid'));
    await expect(page.locator('#sheet .source')).toContainText(VERSION === 3 ? 'Our own model' : 'Z-Anatomy');
  });

  for (const sex of ['male', 'female']) {
    test(`${sex}: structures the audit found misfiled sit under the right main part, on their named side`, async ({ page }, testInfo) => {
      test.skip(testInfo.project.name !== 'chromium', 'data, checked once');
      await open(page, { sex });
      const result = await model(page, () => {
        const m = window.bodyModel, b = m.body(), keys = Object.keys(b.entries);
        const entryOf = name => { const part = b.parts.find(p => p.name === name); if (!part) return null; return keys.find(key => b.entries[key].includes(part.index)) || 'none'; };
        /* a structure named for one side lies wholly on the other only where the name is not a side of the body */
        const misplaced = b.parts.filter(p => /^(left|right)\b/i.test(p.name) && !/ventricle|atri|valve|cusp|papillary|chorda|conus|coronary|cardiac|marginal (branch|artery|vein)|interventricular|hepatic|liver|portal|gastr|colic|epiploic|lobe|segment|bronch|lung|pulmonary|vagus|crus of|bundle|brachiocephalic|subclavian|carotid|duct/i.test(p.name)
          && (/^left/i.test(p.name) ? p.max[0] < -0.5 : p.min[0] > 0.5)).map(p => p.name);
        return {
          colon: (b.entries.colon || []).map(i => b.parts[i].name).filter(name => /mesocolon|mesentery/i.test(name)),
          maxillary: entryOf('Left maxillary nerve') || entryOf('Maxillary nerve'),
          teeth: b.parts.filter(p => /teeth|tooth/i.test(p.name)).map(p => p.layer),
          lips: b.parts.filter(p => /^lips?$/i.test(p.name)).map(p => p.layer),
          coronary: (b.entries.coronaryArteries || []).map(i => b.parts[i].name).filter(name => /femoral|humeral|callosomarginal|colon|scapular/i.test(name)),
          valves: (b.entries.heartValves || []).map(i => b.parts[i].name).filter(name => /ileocecal/i.test(name)),
          misplaced,
        };
      });
      expect(result.colon, 'mesocolon is not colon').toEqual([]);
      if (result.maxillary) expect(result.maxillary).toBe('cranialNerves');
      expect(new Set(result.teeth)).toEqual(new Set(['skeleton']));
      for (const layer of result.lips) expect(layer).toBe('skin');
      expect(result.coronary, 'only the heart\'s own arteries are coronary').toEqual([]);
      expect(result.valves).toEqual([]);
      expect(result.misplaced, 'left and right names match the side').toEqual([]);
    });
  }

  test('almost every structure falls under a main part\'s notes', async ({ page }) => {
    for (const sex of ['male', 'female']) {
      await open(page, { sex });
      const share = await model(page, () => { const body = window.bodyModel.body(); return [...body.entryOf].filter(at => at >= 0).length / body.parts.length; });
      expect(share, sex).toBeGreaterThan(0.97);
    }
  });
});

test.describe('picking and the sheet', () => {
  test.use({ reducedMotion: 'reduce' });
  test('clicking the model selects the structure under the pointer', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    await open(page, { view: 'skeleton' });
    const femur = await model(page, () => window.bodyModel.findPart('Left femur'));
    const point = await model(page, index => window.bodyModel.screenOf(index), femur);
    await page.mouse.click(point.x, point.y);
    await settle(page);
    await expect(page.locator('#sheetTitle')).toHaveText('Left femur');
    await expect(page.locator('#sheet .aka')).toContainText('Femur');
  });

  test('picking a piece of an organ selects the organ on that side', async ({ page }) => {
    await open(page, { sex: 'female', view: 'organs' });
    const segment = await model(page, () => { const parts = window.bodyModel.body().parts, index = parts.findIndex(part => /(segment|lobe) of left lung$/.test(part.name)); return { index, name: parts[index]?.name }; });
    expect(segment.index).toBeGreaterThan(-1);
    const chosen = await model(page, index => { window.bodyModel.selectPart(index); return window.bodyModel.state.selection.parts.map(other => window.bodyModel.sideOf(other)); }, segment.index);
    expect(chosen.length).toBeGreaterThan(VERSION === 1 ? 5 : 1);
    expect(new Set(chosen)).toEqual(new Set(['left']));
    await expect(page.locator('#sheetTitle')).toHaveText('Lungs');
    await expect(page.locator('#sheet .aka')).toContainText(segment.name);
  });

  test('choosing a part isolates it: it stays solid and the rest fades', async ({ page }) => {
    await open(page, { view: 'organs' });
    await model(page, () => window.bodyModel.selectEntry('liver'));
    const opacities = await model(page, () => { const m = window.bodyModel; return { liver: m.opacityOf(m.entryParts('liver')[0]), heart: m.opacityOf(m.entryParts('heart')[0]) }; });
    expect(opacities.liver).toBe(1);
    expect(opacities.heart).toBeLessThan(0.2);
    await page.locator('#sheet [data-up]').click();   // Back to the organs
    expect(await model(page, () => window.bodyModel.state.selection)).toBeNull();
  });

  test('Next, Previous and the arrow keys step through the main parts in number order', async ({ page }) => {
    await open(page, { view: 'skeleton' });
    await model(page, () => window.bodyModel.selectEntry('skull'));
    await expect(page.locator('#sheet [data-step="1"]')).toHaveText('Next: Mandible');
    await page.locator('#sheet [data-step="1"]').click();
    await expect(page.locator('#sheetTitle')).toHaveText('Mandible');
    await expect(page.locator('#sheet [data-step="-1"]')).toHaveText('Previous: Skull');
    await page.locator('#sheet [data-step="-1"]').click();
    await expect(page.locator('#sheetTitle')).toHaveText('Skull');
    if (!isPhone(page)) {
      await page.keyboard.press('ArrowRight'); await page.keyboard.press('ArrowRight');
      await expect(page.locator('#sheetTitle')).toHaveText('Hyoid bone');
    }
  });

  test('X-ray fades the view\'s outer layer, and the skin slider fades the skin', async ({ page }) => {
    await open(page, { view: 'muscles' });
    const deltoid = await model(page, () => window.bodyModel.entryParts('deltoid')[0]);
    expect(await model(page, index => window.bodyModel.opacityOf(index), deltoid)).toBe(1);
    await page.locator('#contentsBtn').click();
    await page.locator('#xraySwitch').click();
    expect(await model(page, index => window.bodyModel.opacityOf(index), deltoid)).toBeLessThan(0.5);
    await page.locator('#body').fill('60');
    const skin = await model(page, () => window.bodyModel.findPart('Skin'));
    expect(await model(page, index => window.bodyModel.opacityOf(index), skin)).toBeCloseTo(0.6, 1);
  });
});

test.describe('close-ups', () => {
  test.use({ reducedMotion: 'reduce' });
  test.describe.configure({ timeout: 240_000 });
  test('every close-up has a title, an opening text and a view, and every part of it its notes', () => {
    expect(Object.keys(REGIONS).length).toBeGreaterThanOrEqual(15);
    for (const [id, region] of Object.entries(REGIONS)) {
      for (const field of ['name', 'note', 'title', 'figure']) expect(region[field], `${id} ${field}`).toBeTruthy();
      expect(region.text.any || (region.text.female && region.text.male) || region.text[region.sex], `${id} text`).toBeTruthy();
      expect(region.direction, `${id} direction`).toHaveLength(3);
      expect(region.parts.length, `${id} parts`).toBeGreaterThanOrEqual(6);
    }
    for (const [key, entry] of Object.entries(DETAILS)) {
      for (const field of ['name', 'what', 'does', 'bug']) expect(entry[field], `${key} ${field}`).toBeTruthy();
      expect(entry.stats, `${key} stats`).toHaveLength(3);
      for (const text of [entry.what, entry.does, entry.bug]) expect(text, key).not.toMatch(/—/);
    }
  });
  for (const sex of ['female', 'male']) {
    test(`${sex}: each close-up shows its own numbered parts solid, its context faint and nothing else`, async ({ page }, testInfo) => {
      desktopOnly(testInfo);
      const errors = await open(page, { sex });
      const ids = await model(page, () => window.bodyModel.regions());
      expect(ids.length).toBeGreaterThanOrEqual(12);
      expect(ids).toContain(sex === 'female' ? 'vulva' : 'malePelvis');
      expect(ids).not.toContain(sex === 'female' ? 'malePelvis' : 'vulva');
      for (const id of ids) {
        /* a part drawn only when chosen (the clear cornea, which would hide the iris and pupil) may be unseen until it is */
        const seen = await model(page, async ({ id, chosenOnly }) => {
          const m = window.bodyModel; m.setRegion(id); await m.ready();
          const body = m.body(), around = m.around(), order = m.entries();
          return { parts: order.length, order, listed: [...document.querySelectorAll('#sheet .parts button')].map(button => button.dataset.entry), eyebrow: document.querySelector('#sheet .eyebrow').textContent, moving: m.motion().moving, strip: !document.querySelector('#layerStrip').hidden,
            own: [...around.own].filter(index => body.parts[index].layer !== 'skin' && !new RegExp(chosenOnly, 'i').test(body.parts[index].name) && m.opacityOf(index) < 1).length,
            context: [...around.context].filter(index => m.opacityOf(index) === 0 || m.opacityOf(index) > 0.5).length,
            others: body.parts.filter((part, index) => part.layer !== 'skin' && !around.own.has(index) && !around.context.has(index) && m.opacityOf(index) > 0).length,
            clothing: m.clothing().opacity, coverage: m.coverage() };
        }, { id, chosenOnly: SHOWN_WHEN_CHOSEN.source });
        expect(seen.parts, id).toBe(REGIONS[id].parts.filter(key => !(DETAILS[key] || ENTRIES[key]).sex || (DETAILS[key] || ENTRIES[key]).sex === sex).length);   // every listed part is in this body
        expect(seen.listed, id).toEqual(seen.order);   // the sheet lists its numbered parts, in order
        expect({ own: seen.own, context: seen.context, others: seen.others, clothing: seen.clothing, eyebrow: seen.eyebrow, moving: seen.moving, strip: seen.strip }, id).toEqual({ own: 0, context: 0, others: 0, clothing: 0, eyebrow: 'Region', moving: false, strip: false });   // and the strip of layers is the whole body's
        expect(seen.coverage, id).toBeGreaterThan(0.03);
      }
      expect(errors).toEqual([]);
    });
  }
  test('stepping and the story stay inside a region; leaving it brings the whole body back', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    await open(page);
    await model(page, async () => { window.bodyModel.setRegion('heart'); await window.bodyModel.ready(); });
    await settle(page);
    const first = REGIONS.heart.parts.slice(0, 2);
    await page.keyboard.press('ArrowRight');
    expect(await model(page, () => window.bodyModel.state.selection.entry)).toBe(first[0]);
    await expect(page.locator('#sheet .count')).toHaveText(`1 of ${REGIONS.heart.parts.length}`);
    await page.keyboard.press('ArrowRight');
    expect(await place(page)).toMatchObject({ region: 'heart', entry: first[1] });
    await page.locator('#sheet [data-up]').click();   // Back to the heart
    expect(await place(page)).toMatchObject({ region: 'heart', entry: null });
    await page.locator('#sheet [data-watch="heart"]').click();
    await expect(page.locator('#storyCount')).toHaveText(`1 / ${STORIES.heart.length}`);   // the heart's story has steps
    await expect(page.locator('#say')).toHaveAttribute('data-words', STORIES.heart[0].say);
    if (isPhone(page)) await expect(page.locator('#sheet')).toBeHidden();   // phones have no room for it
    else {   // the sheet lists the story's steps, the one being told marked, and any can be clicked
      await expect(page.locator('#sheet [data-go]')).toHaveText(STORIES.heart.map((step, k) => `${k + 1}${step.title}`));
      await expect(page.locator('#sheet [aria-current="true"]')).toHaveText(`1${STORIES.heart[0].title}`);
      await page.locator('#sheet [data-go="2"]').click();
      await expect(page.locator('#storyCount')).toHaveText(`3 / ${STORIES.heart.length}`);
      await expect(page.locator('#sheet [aria-current="true"]')).toHaveText(`3${STORIES.heart[2].title}`);
      await page.locator('#sheet [data-go="0"]').click();
    }
    await expect(page.locator('#crumbs')).toHaveText('›Heart›How the heart beats');
    await expect(page.locator('#soundBtn')).toHaveAttribute('aria-pressed', 'true');   // a story is told aloud
    for (let k = 0; k < 3; k++) await page.locator('#transport [data-story="next"]').click();   // a later step: one side of the heart, its own labels
    await expect(page.locator('#storyCount')).toHaveText(`4 / ${STORIES.heart.length}`);
    await expect(page.locator('#say')).toHaveAttribute('data-words', STORIES.heart[3].say);
    await expect.poll(() => model(page, () => window.bodyModel.sound().key)).toBe('story:heart:3');
    await expect.poll(() => page.locator('#labels .tag:not([hidden])').allTextContents()).toEqual(expect.arrayContaining([expect.stringContaining('Right ventricle'), expect.stringContaining('Pulmonary valve')]));
    await page.locator('#scene').click({ position: { x: 5, y: 5 } });
    await page.keyboard.press('ArrowLeft');   // the arrow keys step through a story too
    await expect(page.locator('#storyCount')).toHaveText(`3 / ${STORIES.heart.length}`);
    await page.locator('#transport [data-story="exit"]').click();
    await settle(page);
    expect(await place(page)).toMatchObject({ region: 'heart', entry: null, story: null });   // Exit: back to where it was started
    await page.locator('#homeBtn').click();
    await settle(page);
    expect(await model(page, () => ({ region: window.bodyModel.state.region, femur: window.bodyModel.entries().includes('femur'), numbered: window.bodyModel.entries().length }))).toEqual({ region: null, femur: true, numbered: expect.any(Number) });
    await expect(page.locator('#views [data-view="body"]')).toHaveAttribute('aria-pressed', 'true');
  });
  test('Contents lists this body\'s regions and opens one; it carries over to the other body when that body has it', async ({ page }) => {
    await open(page, { sex: 'female' });
    await page.locator('#contentsBtn').click();
    await expect(page.locator('#contentsBtn')).toHaveText('Close');
    await expect(page.locator('#contents [data-region="vulva"]')).toBeVisible();
    await expect(page.locator('#contents [data-region="malePelvis"]')).toHaveCount(0);
    expect(await page.locator('#contents h2').allTextContents()).toEqual(['Watch', 'Head and neck', 'Chest and abdomen', 'Pelvis', 'Limbs and back', 'Layers', 'View', 'About', 'Credits and licences']);
    expect(await page.locator('#contents [data-region]').count()).toBe(await model(page, () => window.bodyModel.regions().length));
    await page.locator('#contents [data-region="knee"]').click();
    await settle(page);
    await expect(page.locator('#contents')).toBeHidden();
    await expect(page.locator('#sheetTitle')).toHaveText(REGIONS.knee.title);
    await page.locator('#sexSwitch [data-sex="male"]').click();
    await settle(page);
    expect(await model(page, () => [window.bodyModel.state.sex, window.bodyModel.state.region])).toEqual(['male', 'knee']);
    await model(page, async () => { await window.bodyModel.switchSex('female'); window.bodyModel.setRegion('vulva'); await window.bodyModel.ready(); await window.bodyModel.switchSex('male'); });
    expect(await model(page, () => [window.bodyModel.state.sex, window.bodyModel.state.region])).toEqual(['male', null]);
  });
  test('the midline cut takes away the body\'s left half', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    await open(page, { view: 'skeleton' });
    const femurs = await model(page, () => ['Left femur', 'Right femur'].map(name => window.bodyModel.findPart(name)));
    expect(Math.min(...femurs)).toBeGreaterThanOrEqual(0);
    const cut = async () => { await page.locator('#contentsBtn').click(); await page.locator('#contents [data-toggle="cut"]').click(); await page.locator('#contentsBtn').click(); };
    await cut();
    await settle(page);
    await page.waitForTimeout(300);
    expect(await model(page, femurs => femurs.map(index => window.bodyModel.visibleNow(index)), femurs)).toEqual([false, true]);
    await cut();
    await settle(page);
    expect(await model(page, femurs => window.bodyModel.visibleNow(femurs[0]), femurs)).toBe(true);
  });
  test('female: the modelled vulva, clitoris and urethra sit in her pelvis and meet her scanned organs', async ({ page }) => {
    await open(page, { sex: 'female', view: 'organs' });
    const seen = await model(page, version => {
      const m = window.bodyModel, parts = m.body().parts, named = name => { const part = parts.find(item => item.name === name); if (!part) throw new Error(`no ${name}`); return part; };
      const hips = [named('Left hip bone'), named('Right hip bone')], modelled = parts.filter(part => (version === 3 ? part.own && /clitor|labium|mons pubis|vestib|hymen|urethra|perineal|bulbospong|ischiocavern/i.test(part.name) : part.source === 'Wooten Labs') && part.group !== 'breast');   // the breast's small parts are modelled too, on her chest
      const box = { min: [0, 1, 2].map(c => Math.min(...hips.map(hip => hip.min[c]))), max: [0, 1, 2].map(c => Math.max(...hips.map(hip => hip.max[c]))) };
      const crura = [named('Left crus of clitoris'), named('Right crus of clitoris')], urethra = named('Urethra'), bladder = named('Urinary bladder'), vagina = named('Vagina'), hymen = named('Hymen'), glans = named('Glans of clitoris'), shaft = named('Body of clitoris'), hood = named('Prepuce of clitoris'), anus = parts.find(part => /external anal sphincter$/i.test(part.name)), meatus = named('External urethral orifice');
      return {
        modelled: modelled.length, sources: [...new Set(modelled.map(part => part.layer))].sort(),
        outsidePelvis: modelled.filter(part => part.centre[0] < box.min[0] || part.centre[0] > box.max[0] || part.centre[1] > box.max[1] || part.centre[1] < box.min[1] - 6).map(part => part.name),
        clitorisSpan: Math.max(...crura.map(crus => crus.max[0])) - Math.min(...crura.map(crus => crus.min[0])),
        glansWidth: glans.max[0] - glans.min[0],
        bodyWidth: shaft.max[0] - shaft.min[0], bodyReach: Math.hypot(...shaft.max.map((value, c) => value - shaft.min[c])), hoodWidth: hood.max[0] - hood.min[0], hoodHeight: hood.max[1] - hood.min[1],
        cruraBelowArch: named('Pubic symphysis').min[1] - Math.max(...crura.map(crus => crus.max[1])),
        urethraLength: Math.hypot(...urethra.max.map((value, c) => value - urethra.min[c])),
        urethraToBladder: bladder.min[1] - urethra.max[1],
        vaginaToOpening: Math.hypot(vagina.centre[0] - hymen.centre[0], vagina.min[1] - hymen.centre[1]),
        midline: Math.abs(glans.centre[0]),
        openingToAnus: hymen.centre[2] - anus.centre[2], clitorisBehindSymphysisFront: named('Pubic symphysis').max[2] - glans.centre[2], clitorisBehindSymphysisBack: named('Pubic symphysis').min[2] - glans.centre[2], meatusToOpening: meatus.centre[2] - hymen.centre[2],
      };
    }, VERSION);
    expect(seen.modelled).toBeGreaterThanOrEqual(24);
    expect(seen.sources).toEqual(['muscles', 'organs', 'skin']);
    expect(seen.outsidePelvis).toEqual([]);
    expect(seen.clitorisSpan).toBeGreaterThan(6); expect(seen.clitorisSpan).toBeLessThan(12);   // across the two crura, along the pubic arch
    expect(seen.glansWidth).toBeGreaterThan(0.3); expect(seen.glansWidth).toBeLessThan(1);      // 3–10 mm (Lloyd 2005)
    /* the body is about 25 mm long and 9 wide, the hood 23 mm measured over its curve (Longhurst 2024). Version 3's first ones were
       nearly twice that, and its crura hung 2 cm below the pubic arch they are fixed to. (Version 1's hood is wider than this.) */
    if (VERSION > 1) {
      expect(seen.bodyWidth).toBeLessThan(1.1); expect(seen.bodyReach).toBeGreaterThan(2); expect(seen.bodyReach).toBeLessThan(3.5);
      expect(seen.hoodWidth).toBeLessThan(1.3); expect(seen.hoodHeight).toBeLessThan(1.6);
      expect(seen.cruraBelowArch).toBeLessThan(1.3);
    }
    expect(seen.urethraLength).toBeGreaterThan(3); expect(seen.urethraLength).toBeLessThan(6.5);
    expect(seen.urethraToBladder).toBeLessThan(0.3);   // it reaches the bladder
    expect(seen.vaginaToOpening).toBeLessThan(1.5);    // the vagina comes down to the opening
    expect(seen.midline).toBeLessThan(0.3);
    /* front to back: the clitoris under the pubic symphysis, then the urethra's opening, the vaginal opening, and the
       anus behind that. It once lay right under her anus, and then a hand's breadth behind her pubic bone. (Her crotch
       is longer than the model's: the opening comes out over 4 cm in front of her anus, where 3 to 4 is usual.) */
    expect(seen.clitorisBehindSymphysisFront).toBeGreaterThan(0); expect(seen.clitorisBehindSymphysisBack).toBeLessThan(0.5);   // under the symphysis, at its back edge
    expect(seen.openingToAnus).toBeGreaterThan(2); expect(seen.openingToAnus).toBeLessThan(5);
    expect(seen.meatusToOpening).toBeGreaterThan(0.5);
  });
});

test.describe('peel and glowing points', () => {
  test.use({ reducedMotion: 'reduce' });
  test('the peel fades the body from skin to muscles with no jump, and lands on each layer\'s view', async ({ page }) => {
    await open(page);
    const sweep = await model(page, async () => {
      const m = window.bodyModel, skin = m.findPart('Skin'), out = [];
      for (let k = 0; k <= 10; k++) { m.setPeel(k / 10); await m.ready(); out.push({ skin: m.opacityOf(skin), clothing: m.clothing().opacity, view: m.state.view, blended: !!m.state.blend }); }
      return out;
    });
    expect(sweep[0]).toEqual({ skin: 1, clothing: 1, view: 'body', blended: false });
    expect(sweep[10]).toMatchObject({ skin: 0, clothing: 0, view: 'muscles', blended: false });
    for (let k = 1; k <= 10; k++) {
      expect(sweep[k].skin, `skin at ${k / 10}`).toBeLessThanOrEqual(sweep[k - 1].skin);
      expect(sweep[k - 1].skin - sweep[k].skin, `skin step at ${k / 10}`).toBeLessThan(0.16);   // even steps: no jump anywhere along the way
      expect(sweep[k].clothing, `clothing at ${k / 10}`).toBeLessThanOrEqual(sweep[k - 1].clothing);
    }
    await page.locator('#peel').fill('500');
    await settle(page);
    expect(await model(page, () => window.bodyModel.state.view)).toBe('skeleton');
    await expect(page.locator('#views [data-view="skeleton"]')).toHaveAttribute('aria-pressed', 'true');
  });
  test('glowing points on the whole body open a region, and the region\'s button starts its story', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    await open(page);
    const spots = await model(page, () => { window.bodyModel.frame(performance.now()); return window.bodyModel.spots(); });
    expect(spots).toEqual(expect.arrayContaining(['brain', 'heart', 'hand', 'knee', 'foot']));
    await page.locator('.spot[aria-label="Open the knee"]').click();
    await settle(page);
    await expect(page.locator('#sheetTitle')).toHaveText(REGIONS.knee.title);
    expect(await model(page, () => { window.bodyModel.frame(performance.now()); return window.bodyModel.spots(); })).toEqual([]);   // the points belong to the whole body
    await expect(page.locator('#layerStrip')).toBeHidden();                                                                          // and so do the layers
    await expect(page.locator('#sheet [data-watch="knee"]')).toHaveText('Watch guide');
    await page.locator('#sheet [data-watch="knee"]').click();
    expect(await place(page)).toMatchObject({ region: 'knee', story: 'steps' });
  });
});

test.describe('motion', () => {
  test('a region opens still, and its story sets it moving', async ({ page }) => {
    const errors = await openRegion(page, 'lungs');
    const still = () => model(page, () => { const m = window.bodyModel; return { ...m.motion(), moved: m.body().parts.filter((part, index) => m.moveOf(index)[3] > 0).length }; });
    expect(await still()).toMatchObject({ moving: false, drops: 0, moved: 0 });
    const before = await model(page, () => window.bodyModel.renders());
    await page.waitForTimeout(1500);
    expect(await model(page, () => window.bodyModel.renders())).toBe(before);   // nothing is being redrawn
    await expect(page.locator('#transport')).toBeHidden();
    await expect(page.locator('#say')).toBeHidden();
    await expect(page.locator('#layerStrip')).toBeHidden();                      // in a region the strip is empty
    await page.locator('#sheet [data-watch="lungs"]').click();
    await expect.poll(() => model(page, () => window.bodyModel.motion().moving)).toBe(true);
    expect(errors).toEqual([]);
  });
  test('a region\'s motion on a loop, as a screen left alone plays it, has its words under the model, pauses, and exits to the region at rest', async ({ page }) => {
    const errors = await openRegion(page, 'knee');
    await expect(page.locator('#sheet [data-watch="knee"]')).toHaveText('Watch guide');
    await model(page, () => window.bodyModel.startStory('knee', { loop: true }));
    if (isPhone(page)) await expect(page.locator('#sheet')).toBeHidden();
    else {   // a region in motion keeps its numbered parts in the sheet; picking one closes in on it, and the story plays on
      await expect(page.locator('#sheet .parts button')).toHaveCount(REGIONS.knee.parts.length);
      const eye = () => model(page, () => window.bodyModel.camera.position.toArray());
      await settle(page);
      const whole = await eye();
      const part = page.locator('#sheet .parts button').nth(3);   // the patella
      await part.click();
      await expect(part).toHaveAttribute('aria-current', 'true');
      await settle(page);
      const near = await eye();
      expect(Math.hypot(...near.map((value, axis) => value - whole[axis]))).toBeGreaterThan(5);
      await expect(page.locator('#transport [data-story="play"]')).toHaveText('Pause');
      expect(await model(page, () => window.bodyModel.motion().moving)).toBe(true);
      await part.click();   // picked again: back to the whole knee
      await expect(page.locator('#sheet [aria-current="true"]')).toHaveCount(0);
    }
    await expect(page.locator('#crumbs')).toHaveText('›Knee›How the knee bends');
    await expect(page.locator('#storyTime')).toHaveText(/^\d:\d\d \/ \d:\d\d$/);   // how far through it is, and how long it runs
    await expect.poll(() => model(page, () => window.bodyModel.motion().moving)).toBe(true);
    /* its strip has just Pause and Exit */
    await expect(page.locator('#transport button:visible')).toHaveText(['Pause', 'Exit']);
    await expect(page.locator('#storyCount')).toBeHidden();
    /* the words are the motion's caption for the moment, and change through the cycle */
    const captions = await model(page, () => { const m = window.bodyModel, seen = []; for (const phase of [0.25, 0.75]) { m.holdMotion(phase); m.frame(performance.now()); seen.push([m.motion().caption, document.querySelector('#say').textContent]); } m.holdMotion(null); return seen; });
    for (const [caption, shown] of captions) { expect(caption.length).toBeGreaterThan(12); expect(shown).toBe(caption); }
    expect(captions[0][0]).not.toBe(captions[1][0]);
    expect(await model(page, () => window.bodyModel.sound())).toMatchObject({ on: true, key: 'region:knee' });   // the region's opening, spoken once over its motion
    const phases = () => page.evaluate(async () => { const seen = new Set(); for (let k = 0; k < 8; k++) { seen.add(window.bodyModel.motion().phase); await new Promise(done => setTimeout(done, 100)); } return seen.size; });
    expect(await phases()).toBeGreaterThan(3);
    /* the space bar pauses, as it does a film: the motion, the voice and the music all wait */
    await page.locator('#transport [data-story="play"]').blur();
    await page.keyboard.press(' ');
    await expect(page.locator('#transport [data-story="play"]')).toHaveText('Play');
    expect(await phases()).toBe(1);
    expect(await model(page, () => window.bodyModel.sound())).toMatchObject({ voicePaused: true, musicPlaying: false });
    await page.locator('#transport [data-story="play"]').click();
    await expect(page.locator('#transport [data-story="play"]')).toHaveText('Pause');
    expect(await phases()).toBeGreaterThan(3);
    await page.locator('#transport [data-story="exit"]').click();
    await settle(page);
    expect(await place(page)).toMatchObject({ region: 'knee', story: null });
    expect(await model(page, () => { const m = window.bodyModel; return { ...m.motion(), moved: m.body().parts.filter((part, index) => m.moveOf(index)[3] > 0).length }; })).toMatchObject({ moving: false, drops: 0, moved: 0 });
    await expect(page.locator('#sheetTitle')).toHaveText(REGIONS.knee.title);
    await expect(page.locator('#transport')).toBeHidden();
    expect(errors).toEqual([]);
  });
  test('while the heart beats the chambers squeeze in turn, the valves open and shut, and blood runs through both sides', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    const errors = await openRegion(page, 'heart');
    await model(page, () => window.bodyModel.startStory('heart', { aloud: false, loop: true }));   // the beat on its own, as a screen left alone shows it
    await expect.poll(() => model(page, () => window.bodyModel.motion().moving)).toBe(true);
    await settle(page);
    const at = phase => model(page, phase => {
      const m = window.bodyModel, parts = m.body().parts, find = pattern => parts.findIndex(part => pattern.test(part.name)), opacity = pattern => m.opacityOf(find(pattern));
      m.holdMotion(phase); m.frame(performance.now());
      const scale = pattern => { const move = m.moveOf(find(pattern)); return move[3] === 3 ? 1 : move[12]; };   // how far a part is drawn in toward its pivot: 1 is not at all (kind 3 is drawn down at one end, not in)
      const valve = name => m.models().find(model => model.name === name);   // each valve is a model of its own while the heart beats, drawn in place of the source's leaflets
      return { ...m.motion(), tricuspid: valve('tricuspid').open, aortic: valve('aortic').open, mitral: valve('mitral'), leaflet: opacity(/leaflet of mitral valve$/), wall: opacity(/^Wall of (left )?ventricle$/), atrium: scale(/^Cavity of right atrium$/), ventricle: scale(/^Cavity of left ventricle$/) };
    }, phase);
    const topUp = await at(0.07), ejecting = await at(0.3), refilling = await at(0.8);
    expect(topUp).toMatchObject({ moving: true, drops: 4800, caption: expect.stringContaining('Atria squeeze') });
    expect(topUp.atrium).toBeLessThan(0.83); expect(topUp.ventricle).toBe(1);
    expect(ejecting.atrium).toBe(1); expect(ejecting.ventricle).toBeLessThan(0.76);
    expect(ejecting.tricuspid).toBe(0); expect(ejecting.aortic).toBe(1);                  // inflow shut, outflow open
    expect(refilling.tricuspid).toBe(1); expect(refilling.aortic).toBe(0);                // and the other way round
    expect(refilling.mitral).toMatchObject({ shown: true, solid: 1 });                    // a valve is always there to see: it opens, it does not fade,
    expect([ejecting.leaflet, refilling.leaflet]).toEqual([0, 0]);                        // and the source's shut leaflets are not drawn under it
    expect([refilling.atrium, refilling.ventricle]).toEqual([1, 1]);
    await expect(page.locator('#say span')).toHaveText(['Atria squeeze', 'Ventricles squeeze', 'Heart refills']);   // the three moments stay put,
    await expect(page.locator('#say span.now')).toHaveText('Heart refills');                                          // and the one it is in is lit
    expect(refilling.wall).toBeLessThan(0.4);                                             // the walls are glass, so the blood shows
    const before = await model(page, () => { window.bodyModel.holdMotion(null); return window.bodyModel.renders(); });
    /* the labels hold their places while the heart moves under them */
    await page.waitForTimeout(600);
    const layouts = await page.evaluate(async () => {
      const seen = new Set();
      for (let k = 0; k < 20; k++) { seen.add([...document.querySelectorAll('#labels .tag')].filter(tag => !tag.hidden).map(tag => tag.textContent + tag.style.transform).join('|')); await new Promise(done => setTimeout(done, 100)); }
      return [...seen];
    });
    expect(layouts).toHaveLength(1); expect(layouts[0]).toContain('Right atrium');
    await page.waitForTimeout(700);
    expect(await model(page, () => window.bodyModel.renders())).toBeGreaterThan(before);   // it keeps moving
    await page.locator('#transport [data-story="exit"]').click();
    expect(await model(page, () => { const m = window.bodyModel, wall = m.body().parts.findIndex(part => /^Wall of (left )?ventricle$/.test(part.name)); return { ...m.motion(), wall: m.opacityOf(wall), still: m.moveOf(wall).every(value => value === 0) }; })).toMatchObject({ moving: false, drops: 0, wall: 1, still: true });
    expect(await model(page, () => ({ models: window.bodyModel.models().length, leaflet: window.bodyModel.opacityOf(window.bodyModel.findPart('Anterior leaflet of mitral valve')) }))).toEqual({ models: 0, leaflet: 1 });   // at rest, the valves are the source's again
    expect(errors).toEqual([]);
  });
  for (const sex of ['male', 'female']) {
    test(`every region of the ${sex} body that has a motion has a story that runs it, with a caption for each moment`, async ({ page }, testInfo) => {
      desktopOnly(testInfo);
      test.setTimeout(240_000);
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.goto(`/?sex=${sex}`);
      await page.waitForSelector('html[data-model-ready="true"]', { timeout: 60_000 });
      const regions = await model(page, () => window.bodyModel.regions().filter(id => window.bodyModel.motions().includes(id)));
      expect(regions.length).toBeGreaterThan(12);
      for (const id of regions) {
        const seen = await model(page, async id => {
          const m = window.bodyModel, wait = ms => new Promise(done => setTimeout(done, ms));
          m.setRegion(id); await m.ready();
          const button = document.querySelector('#sheet [data-watch]').textContent, still = m.motion().moving;
          m.startStory(id, { aloud: false, loop: true });
          for (let tries = 0; tries < 100 && !m.motion().moving; tries++) await wait(50);   // its layers arrive, then it starts
          const moments = [];
          for (const phase of [0.05, 0.3, 0.55, 0.8]) {
            m.holdMotion(phase); m.frame(performance.now());
            const moves = m.body().parts.map((part, index) => m.moveOf(index)), moved = moves.filter(move => move[3] > 0);
            moments.push({ ...m.motion(), moved: moved.length, finite: moves.flat().every(Number.isFinite), words: document.querySelector('#say').textContent, trail: document.querySelector('#crumbs').textContent });
          }
          m.holdMotion(null); m.exitStory();
          return { button, still, moments };
        }, id);
        expect(seen.still, `${id} opens still`).toBe(false);
        expect(seen.button, id).toBe('Watch guide');
        expect(NARRATION[`region:${id}`], `${id} has words for the voice`).toBeTruthy();
        for (const moment of seen.moments) {
          expect(moment, id).toMatchObject({ moving: true, finite: true });
          expect(moment.caption.length, `${id} has a caption`).toBeGreaterThan(12);
          expect(moment.caption.length, `${id}'s caption fits under the model`).toBeLessThan(190);
          /* the joints and the back light the muscles that work them, and the hormone glands are lit in their turn (a hormone goes wherever the blood goes); these move nothing: every other region moves something or has something flowing */
          if (['shoulder', 'elbow', 'hip', 'knee', 'foot', 'hand', 'spine', 'hormones'].includes(id)) expect(moment.moved, `${id}: nothing is moved`).toBe(0);
          else expect(moment.moved + moment.drops, `${id} moves something or has something flowing`).toBeGreaterThan(0);
          expect(moment.words.length, `${id}'s words are under the model`).toBeGreaterThan(12);
          expect(moment.trail, id).toBe(`›${REGIONS[id].name}›${MOTIONS[id].watch.charAt(0).toUpperCase()}${MOTIONS[id].watch.slice(1)}`);
        }
      }
      expect(errors).toEqual([]);
    });
  }
  test('a step of the heart\'s story plays its own stretch of the beat, slowed, with one side\'s blood', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    await openRegion(page, 'heart');
    expect(await model(page, () => window.bodyModel.motion().moving)).toBe(false);
    await page.locator('#sheet [data-watch="heart"]').click();
    for (let k = 0; k < 3; k++) await page.locator('#transport [data-story="next"]').click();
    await expect(page.locator('#say')).toHaveAttribute('data-words', STORIES.heart[3].say);
    await page.waitForTimeout(500);
    const phases = await page.evaluate(async () => { const seen = []; for (let k = 0; k < 30; k++) { seen.push(window.bodyModel.motion().phase); await new Promise(done => setTimeout(done, 100)); } return seen; });
    const [from, to] = STORIES.heart[3].span;
    expect(Math.min(...phases)).toBeGreaterThan(from - 0.001); expect(Math.max(...phases)).toBeLessThan(to + 0.001);
    expect(new Set(phases).size).toBeGreaterThan(10);   // and it moves through it
    /* the step cuts the heart open: the walls solid, the chambers emptied, the valves inside to be seen */
    await expect.poll(() => model(page, () => window.bodyModel.motion().open)).toBe(1);
    expect(await model(page, () => { const m = window.bodyModel; return [/^Wall of (left )?ventricle$/, /^Cavity of right ventricle$/].map(name => m.opacityOf(m.body().parts.findIndex(part => name.test(part.name)))); })).toEqual([1, 0]);
    expect(await model(page, () => window.bodyModel.models().filter(valve => valve.shown).map(valve => valve.name))).toEqual(expect.arrayContaining(['tricuspid', 'pulmonary']));
    /* a modelled valve is picked as the part it stands in for */
    const picked = await model(page, () => { const m = window.bodyModel, at = m.screenOf(m.body().parts.findIndex(part => /^(Anterior|Anterosuperior) leaflet of tricuspid valve$/.test(part.name))), names = new Set(); for (let dx = -30; dx <= 30; dx += 10) for (let dy = -30; dy <= 30; dy += 10) { const hit = m.pick(at.x + dx, at.y + dy); if (hit >= 0) names.add(m.part(hit).name); } return [...names]; });
    expect(picked.some(name => /leaflet of tricuspid valve$/.test(name))).toBe(true);
    /* Pause, in the strip under the heart: the motion and the voice both wait */
    const play = page.locator('#transport [data-story="play"]');
    await expect(play).toHaveText('Pause');
    await play.click();
    await expect(play).toHaveText('Play');
    const held = await page.evaluate(async () => { const seen = new Set(); for (let k = 0; k < 8; k++) { seen.add(window.bodyModel.motion().phase); await new Promise(done => setTimeout(done, 100)); } return seen.size; });
    expect(held).toBe(1);
    expect(await model(page, () => window.bodyModel.sound())).toMatchObject({ key: 'story:heart:3', voicePaused: true, musicPlaying: false });
    await play.click();
    await expect(play).toHaveText('Pause');
    const resumed = await page.evaluate(async () => { const seen = new Set(); for (let k = 0; k < 20; k++) { seen.add(window.bodyModel.motion().phase); await new Promise(done => setTimeout(done, 100)); } return seen.size; });
    expect(resumed).toBeGreaterThan(3);   // watched for long enough to outlast the breath at the end of a stretch
    expect(await model(page, () => window.bodyModel.sound())).toMatchObject({ key: 'story:heart:3', voicePaused: false, musicPlaying: true });
    await page.locator('#transport [data-story="exit"]').click();
    await page.waitForTimeout(1500);
    expect(await model(page, () => ({ moving: window.bodyModel.motion().moving, open: window.bodyModel.motion().open, models: window.bodyModel.models().length }))).toEqual({ moving: false, open: 0, models: 0 });   // the story over, the heart is closed up and at rest
    await expect(page.locator('#sheet [data-watch="heart"]')).toHaveText('Watch guide');   // and its button starts it again
  });
  test('with reduced motion a story shows its steps and its words, and nothing moves', async ({ browser }, testInfo) => {
    desktopOnly(testInfo);
    const context = await browser.newContext({ reducedMotion: 'reduce' }), page = await context.newPage();
    await page.addInitScript(() => { const play = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { this.muted = true; return play.call(this); }; });
    await openRegion(page, 'knee');
    await page.locator('#sheet [data-watch="knee"]').click();
    await expect(page.locator('#say')).toHaveAttribute('data-words', STORIES.knee[0].say);
    await page.waitForTimeout(600);
    expect(await model(page, () => window.bodyModel.motion())).toMatchObject({ moving: false, drops: 0 });
    await openRegion(page, 'heart');
    await page.locator('#sheet [data-watch="heart"]').click();
    for (let k = 0; k < 3; k++) await page.locator('#transport [data-story="next"]').click();
    await expect(page.locator('#say')).toHaveAttribute('data-words', STORIES.heart[3].say);
    await page.waitForTimeout(600);
    expect(await model(page, () => window.bodyModel.motion())).toMatchObject({ moving: false, open: 0 });   // the heart is not cut open, and does not beat
    await context.close();
  });
});

test.describe('navigation', () => {
  test.use({ reducedMotion: 'reduce' });
  test('the title goes home from anywhere: out of the region, the selection cleared, the skin layer, the camera reset', async ({ page }) => {
    await open(page);
    const start = await model(page, () => ({ position: window.bodyModel.camera.position.toArray(), target: window.bodyModel.controls.target.toArray() }));
    await page.locator('#find').fill('mitral valve');
    await page.keyboard.press('Enter');
    await settle(page);
    expect(await place(page)).toMatchObject({ region: 'heart', entry: 'heartMitralValve' });
    await expect(page.locator('.trail')).toHaveText(new RegExp(`^\\s*${NAME}\\s*›Heart›Mitral valve\\s*$`));
    await page.locator('#homeBtn').click();
    await settle(page);
    expect(await place(page)).toEqual({ region: null, view: 'body', entry: null, story: null, contents: false });
    await expect(page.locator('#crumbs')).toHaveText('');
    await expect(page.locator('#layerStrip')).toBeVisible();
    if (isPhone(page)) await expect(page.locator('#sheet')).toBeHidden();   // a phone gives the model the screen at home
    else await expect(page.locator('#sheetTitle')).toHaveText('The body');
    const home = await model(page, () => ({ position: window.bodyModel.camera.position.toArray(), target: window.bodyModel.controls.target.toArray() }));
    for (const key of ['position', 'target']) home[key].forEach((value, axis) => expect(value, `${key} ${axis}`).toBeCloseTo(start[key][axis], 1));
    /* from another layer, and from a story */
    await page.locator('#views [data-view="skeleton"]').click();
    await settle(page);
    await watchFromHome(page, '');   // Tour the body
    expect(await place(page)).toMatchObject({ story: 'tour' });
    await expect(page.locator('#crumbs')).toHaveText('›Tour of the body');
    await page.locator('#homeBtn').click();
    await settle(page);
    expect(await place(page)).toEqual({ region: null, view: 'body', entry: null, story: null, contents: false });
  });
  test('Escape goes up one level: Contents closes, a story exits, a part goes back to its region, a region goes home', async ({ page }) => {
    await open(page);
    await page.locator('#contentsBtn').click();
    await page.locator('#contents [data-region="heart"]').click();
    await settle(page);
    await page.locator('#sheet [data-entry="heartMitralValve"]').click();
    await settle(page);
    expect(await place(page)).toMatchObject({ region: 'heart', entry: 'heartMitralValve' });
    await page.locator('#contentsBtn').click();
    await expect(page.locator('#contents')).toBeVisible();
    await expect(page.locator('#crumbs')).toHaveText('›Contents');
    await page.keyboard.press('Escape');
    await expect(page.locator('#contents')).toBeHidden();
    await expect(page.locator('#contentsBtn')).toHaveText('Contents');
    expect(await place(page)).toMatchObject({ region: 'heart', entry: 'heartMitralValve' });   // what was under it kept its place
    await page.keyboard.press('Escape');
    expect(await place(page)).toMatchObject({ region: 'heart', entry: null });
    await page.locator('#sheet [data-watch="heart"]').click();
    expect(await place(page)).toMatchObject({ region: 'heart', story: 'steps' });
    await page.keyboard.press('Escape');
    await settle(page);
    expect(await place(page)).toMatchObject({ region: 'heart', entry: null, story: null });
    await page.keyboard.press('Escape');
    await settle(page);
    expect(await place(page)).toMatchObject({ region: null, entry: null, story: null });
    /* on the whole body a part goes back to its layer */
    await page.locator('#views [data-view="skeleton"]').click();
    await settle(page);
    await model(page, () => window.bodyModel.selectEntry('femur'));
    await expect(page.locator('#sheet [data-up]')).toHaveText('Back to the skeleton');
    await expect(page.locator('#layerStrip')).toBeHidden();   // on a part the strip is empty
    await page.keyboard.press('Escape');
    expect(await place(page)).toMatchObject({ region: null, view: 'skeleton', entry: null });
    await expect(page.locator('#layerStrip')).toBeVisible();
  });
  test('Contents starts a story, and Exit returns to where it was started', async ({ page }) => {
    await open(page, { sex: 'female' });
    await page.locator(isPhone(page) ? '#contentsBtn' : '#sheet [data-contents]').click();   // Everything on this site
    await expect(page.locator('#contents')).toBeVisible();
    const watch = await page.locator('#contentsWatch button').allTextContents();
    const moving = await model(page, () => window.bodyModel.regions().filter(id => window.bodyModel.motions().includes(id)));
    expect(watch).toHaveLength(moving.length + 1);   // every region of this body that has a motion, and the tour
    for (const row of watch) expect(row).toMatch(/\d+ min$/);
    expect(watch[0]).toMatch(/^Tour of the body/);
    await page.locator('#contents [data-watch="lungs"]').click();
    await expect(page.locator('#contents')).toBeHidden();
    expect(await place(page)).toMatchObject({ region: 'lungs', story: 'steps', contents: false });
    await expect(page.locator('#crumbs')).toHaveText('›Lungs and airways›How you breathe');
    await expect(page.locator('#say')).toHaveAttribute('data-words', STORIES.lungs[0].say);
    await page.locator('#transport [data-story="exit"]').click();
    await settle(page);
    expect(await place(page)).toEqual({ region: null, view: 'body', entry: null, story: null, contents: false });   // home, where it was started
    /* the layers, and the credits */
    await page.locator('#contentsBtn').click();
    await page.locator('#contents [data-layer="nerves"]').click();
    await settle(page);
    expect(await place(page)).toMatchObject({ region: null, view: 'nerves', contents: false });
    await page.locator('#contentsBtn').click();
    await expect(page.locator('#contents a', { hasText: 'Wooten Labs' })).toHaveAttribute('href', 'https://wooten-labs.com');
    await expect(page.locator('#contents #credits')).toContainText('BodyParts3D');   // the credits are in Contents: the page is the viewer and nothing else
    expect(await page.evaluate(() => document.documentElement.scrollHeight <= window.innerHeight + 1)).toBe(true);
  });
  test('the tour of the body steps through the main parts, each with its name and notes under the model', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    await open(page);
    await expect(page.locator('#sheet [data-watch=""]')).toHaveText(/^Tour the body, \d+ min$/);
    await page.locator('#sheet [data-watch=""]').click();
    await settle(page);
    const stops = await model(page, () => window.bodyModel.state.story.steps.map(step => step.entry));
    expect(stops.length).toBeGreaterThan(25);
    expect(await place(page)).toMatchObject({ story: 'tour', entry: stops[0], view: 'skeleton' });
    await expect(page.locator('#storyCount')).toHaveText(`1 / ${stops.length}`);
    await expect(page.locator('#say')).toHaveAttribute('data-words', `${ENTRIES[stops[0]].name}. ${ENTRIES[stops[0]].what} ${ENTRIES[stops[0]].does}`);
    await expect.poll(() => model(page, () => window.bodyModel.sound().key)).toBe(`entry:${stops[0]}`);
    await expect(page.locator('#transport [data-story="prev"]')).toBeDisabled();
    await page.locator('#transport [data-story="next"]').click();
    await settle(page);
    expect(await place(page)).toMatchObject({ story: 'tour', entry: stops[1] });
    await page.locator('#transport [data-story="exit"]').click();
    await settle(page);
    expect(await place(page)).toEqual({ region: null, view: 'body', entry: null, story: null, contents: false });
  });
});

test.describe('sound', () => {
  test.use({ reducedMotion: 'reduce' });
  test('sound is off until asked for; then music plays alone, and the voice speaks only inside a story', async ({ page }, testInfo) => {
    desktopOnly(testInfo);
    const errors = await open(page);
    expect(await model(page, () => window.bodyModel.sound())).toMatchObject({ on: false, clip: null, musicPlaying: false });
    await page.locator('#soundBtn').click();
    await expect(page.locator('#soundBtn')).toHaveAttribute('aria-pressed', 'true');
    await expect.poll(() => model(page, () => window.bodyModel.sound())).toMatchObject({ on: true, key: null, clip: null, speaking: false, music: 'music.mp3', musicPlaying: true });   // music, and no voice: nothing is told until a story is started
    await page.locator('#sheet [data-watch="heart"]').click();
    await settle(page);
    const spoken = STORIES.heart.findIndex((step, k) => !SILENT.includes(`story:heart:${k}`));   // the first step that has a recording
    for (let k = 0; k < spoken; k++) await page.locator('#transport [data-story="next"]').click();
    await expect.poll(() => model(page, () => window.bodyModel.sound())).toMatchObject({ key: `story:heart:${spoken}`, speaking: true });
    expect((await model(page, () => window.bodyModel.sound())).musicLevel).toBeLessThan(0.1);   // the music drops under the voice
    await page.waitForTimeout(1500);
    expect(await model(page, () => window.bodyModel.state.story.index)).toBe(spoken);   // the story waits for the voice
    await page.locator('#soundBtn').click();
    expect(await model(page, () => window.bodyModel.sound())).toMatchObject({ on: false, speaking: false, musicPlaying: false });
    expect(errors).toEqual([]);
  });
});

test.describe('layout', () => {
  test('the model gets most of the screen and nothing scrolls sideways', async ({ page }) => {
    await open(page);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    const free = await model(page, () => window.bodyModel.freeRect());
    const viewport = page.viewportSize();
    expect((free.right - free.left) * (free.bottom - free.top)).toBeGreaterThan(viewport.width * viewport.height * (isPhone(page) ? 0.35 : 0.3));
  });

  test('four places and nothing over another: the bar, the model with its strip, the sheet, and Contents over the stage', async ({ page }) => {
    await open(page);
    const viewport = page.viewportSize(), box = selector => page.locator(selector).boundingBox();
    const check = async strip => {
      const [bar, stage, sheet, under] = [await box('.bar'), await box('#stage'), await box('#sheet'), await box(strip)];
      expect(bar.y).toBe(0); expect(stage.y).toBeGreaterThanOrEqual(bar.y + bar.height - 1);
      expect(under.y).toBeGreaterThanOrEqual(stage.y); expect(under.y + under.height).toBeLessThanOrEqual(stage.y + stage.height);   // the strip is at the foot of the model
      if (!sheet) return;
      if (isPhone(page)) { expect(sheet.y).toBeGreaterThanOrEqual(stage.y + stage.height - 1); expect(sheet.width).toBeGreaterThan(viewport.width - 2); expect(sheet.y + sheet.height).toBeCloseTo(viewport.height, 0); }   // phones: the sheet along the bottom, under the strip
      else { expect(sheet.x).toBeGreaterThanOrEqual(stage.x + stage.width - 1); expect(sheet.width).toBeGreaterThanOrEqual(340); expect(sheet.width).toBeLessThanOrEqual(380); }                                               // else at the side
    };
    await check('#layerStrip');
    await model(page, () => window.bodyModel.selectEntry('heart'));
    expect(await box('#layerStrip')).toBeNull();
    await page.locator('#sheet [data-up]').click();
    await watchFromHome(page, 'heart');
    await settle(page);
    if (isPhone(page)) await expect(page.locator('#sheet')).toBeHidden();   // on a phone a story has the whole stage
    await check('#transport');
    const [say, transport] = [await box('#say'), await box('#transport')];
    expect(say.y + say.height).toBeLessThanOrEqual(transport.y);   // its words sit just above the strip
    await page.locator('#contentsBtn').click();             // which ends the story
    const [bar, contents] = [await box('.bar'), await box('#contents')];
    expect(contents.width).toBeGreaterThan(viewport.width - 2);
    expect(contents.y).toBeGreaterThanOrEqual(bar.y + bar.height - 1);
    expect(contents.y + contents.height).toBeCloseTo(viewport.height, 0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  });
});

/* Sizes from the models themselves, against published adult ranges. Lengths are along each structure's long axis. */
test.describe('anatomy', () => {
  test.describe.configure({ timeout: 180_000 });
  test('female: a slim young body', async ({ page }, testInfo) => {
    test.skip(testInfo.project.name !== 'chromium', 'geometry, checked once');
    await open(page, { sex: 'female' });
    const waist = await model(page, () => {
      const m = window.bodyModel, skin = m.findPart('Skin'), points = m.points(skin, Infinity), height = m.size('skin').y;
      /* the narrowest trunk width between the hips and the ribs, and the depth there. Her forearms hang beside her
         waist: the trunk is the run of points through the midline with no gap of 3 cm across. */
      let best = null;
      for (let y = 0.56 * height; y <= 0.66 * height; y += 0.5) {
        const across = points.filter(p => Math.abs(p[1] - y) < 1.5).sort((a, b) => a[0] - b[0]);   // versions 1 and 2 give about 2,000 of the skin's points, version 3 all of them: it has few where the skin is smooth
        const start = across.findIndex(p => p[0] >= 0);
        if (start < 1) continue;
        let low = start - 1, high = start;
        while (low > 0 && across[low][0] - across[low - 1][0] < 3) low--;
        while (high < across.length - 1 && across[high + 1][0] - across[high][0] < 3) high++;
        const row = across.slice(low, high + 1);
        if (row.length < 8) continue;
        const width = row.at(-1)[0] - row[0][0], depth = Math.max(...row.map(p => p[2])) - Math.min(...row.map(p => p[2]));
        if (!best || width < best.width) best = { width, depth };
      }
      return { ...best, source: m.part(skin).source };
    });
    expect(waist.source).toBe(VERSION === 3 ? 'Wooten Labs' : 'MakeHuman');
    expect(waist.width, 'a waist was measured').toBeDefined();
    expect(waist.width, 'waist width').toBeLessThan(28);
    expect(waist.depth, 'waist depth').toBeLessThan(21);
  });

  const RANGES = {
    male: { height: [160, 190], femur: [42, 52], humerus: [28, 37], tibia: [33, 43], kidney: [9, 13.5], heart: [10, 15], spleen: [8, 14], trachea: [9, 15], spinalCord: [38, 50], pelvisWidth: [24, 32] },
    /* her scanned heart is about 15.5 cm long, above the usual 12–14 cm; the Visible Human Female was 59 and died of a heart
       attack, so this range allows for her heart as scanned rather than a typical one. Version 3's heart is modelled at a typical size */
    female: { height: [150, 180], femur: [38, 48], humerus: [25, 34], tibia: [30, 40], kidney: [9, 13.5], heart: VERSION === 3 ? [9, 14] : [9, 16.5], spleen: [8, 14], trachea: [8, 14], spinalCord: [35, 48], pelvisWidth: [25, 34], uterus: [5, 10] },
  };
  for (const sex of ['male', 'female']) {
    test(`${sex}: every measurement falls inside its published range`, async ({ page }, testInfo) => {
      test.skip(testInfo.project.name !== 'chromium', 'geometry, checked once');
      await open(page, { sex });
      for (const view of ['skeleton', 'nerves']) { await page.locator(`#views [data-view="${view}"]`).click(); await settle(page); }
      const measured = await model(page, () => {
        const m = window.bodyModel;
        const lengthOf = (key, side) => m.lengthOf(key, side);
        return {
          height: m.size('skin').y, femur: lengthOf('femur', 'left'), humerus: lengthOf('humerus', 'left'), tibia: lengthOf('tibia', 'left'),
          kidney: lengthOf('kidney', 'left'), heart: lengthOf('heart'), spleen: lengthOf('spleen'), trachea: lengthOf('trachea'), spinalCord: lengthOf('spinalCord'),
          pelvisWidth: m.size('hipBone').x, uterus: m.entryParts('uterus').length ? lengthOf('uterus') : null,
        };
      });
      for (const [name, [low, high]] of Object.entries(RANGES[sex])) {
        expect(measured[name], `${sex} ${name}`).toBeGreaterThanOrEqual(low);
        expect(measured[name], `${sex} ${name}`).toBeLessThanOrEqual(high);
      }
      expect(measured.femur / measured.height, 'femur share of height').toBeGreaterThan(0.24);
      expect(measured.femur / measured.height, 'femur share of height').toBeLessThan(0.29);
    });

    test(`${sex}: bone and muscle stay inside the skin`, async ({ page }, testInfo) => {
      test.skip(testInfo.project.name !== 'chromium', 'geometry, checked once');
      test.setTimeout(480_000);   // 6,000 points against every triangle of the skin
      await open(page, { sex, view: 'muscles' });
      const share = await model(page, () => {
        const m = window.bodyModel, parts = m.body().parts, skin = [m.findPart('Skin')];
        const pick = layer => parts.filter(part => part.layer === layer).map(part => part.index);
        return { skeleton: m.inside(pick('skeleton'), skin, 3000, true), muscles: m.inside(pick('muscles'), skin, 3000, true) };
      });
      expect(share.skeleton, `${sex} bone inside the skin`).toBeGreaterThan(0.97);
      expect(share.muscles, `${sex} muscle inside the skin`).toBeGreaterThan(0.98);
    });

    test(`${sex}: no organ passes through bone`, async ({ page }, testInfo) => {
      test.skip(testInfo.project.name !== 'chromium', 'geometry, checked once');
      test.setTimeout(480_000);   // every point of ten organs against every bone
      await open(page, { sex, view: 'organs' });   // the organs view loads the skeleton too, as faint context
      const results = await model(page, () => {
        const m = window.bodyModel, parts = m.body().parts;
        const solid = part => part.layer === 'skeleton' && !/cartilage|dis[ck]|ligament|membrane|meniscus|symphysis/i.test(part.name);
        const fittedBones = parts.filter(part => solid(part) && (part.fitted || part.source === 'BodyParts3D')).map(part => part.index);
        const scannedBones = parts.filter(part => solid(part) && !part.fitted && part.source !== 'BodyParts3D').map(part => part.index);
        const out = {};
        for (const key of ['heart', 'lungs', 'liver', 'kidney', 'spleen', 'stomach', 'bladder', 'pancreas', 'uterus', 'prostate']) {
          const organ = m.entryParts(key);
          if (!organ.length) continue;
          out[key] = { placed: m.inside(organ, fittedBones), scanned: scannedBones.length ? m.inside(organ, scannedBones) : 0 };
        }
        return out;
      });
      /* bones and organs that were placed, fitted or registered: under 2% of an organ's points may touch the inside of a bone */
      for (const [key, { placed }] of Object.entries(results)) expect(placed, `${sex} ${key} inside placed bone`).toBeLessThan(0.02);
      /* scanned organ against scanned bone of the same person (her lungs against her own sternum): left as scanned, under 1% */
      for (const [key, { scanned }] of Object.entries(results)) expect(scanned, `${sex} ${key} inside scanned bone`).toBeLessThan(0.01);
    });
  }
});
