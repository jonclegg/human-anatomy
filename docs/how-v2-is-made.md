# How version 2 is made

Version 2 (`site/v2/`) is the same website as version 1 (`site/body/`) with new bodies. The page, close-ups, stories and search work the same way. The anatomy data, part of the text and the build are new.

## Why new bodies

Version 1 joins parts from four different bodies: BodyParts3D, Z-Anatomy, the NIH Visible Human scans and the Open Anatomy atlases. Each source was stretched to fit the others. Most of its errors come from that: vessels that run through bone, muscles that miss their attachments, and organs that overlap.

Version 2 starts from one body. [Z-Anatomy](https://www.z-anatomy.com) is an atlas of one adult man, drawn on the BodyParts3D scans. Its parts already fit each other, so nothing of it is stretched. What it lacks comes from [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/), which is the same man in the same position, so those parts only need to be moved, not reshaped.

## How accurate is it?

Nobody with medical training has reviewed version 2. The checks below measure what a program can measure. They do not prove the anatomy is right, and mistakes will remain. It is not medical advice.

- `scripts/v2/audit.py` lists soft parts that run into bone, parts with no twin on the other side, twins that differ, and two parts drawn in one place.
- `npm run test:body` with `BODY_SITE=v2` checks sizes against published adult ranges, organs against bone, bone and muscle against the skin, and every page, story and animation.

Known limits:

- **Her body is mostly his, reshaped.** No free model of a whole female body exists. Her uterus, tubes, ovaries and breasts come from the Visible Human Female; her vulva and clitoris are built in code from published measurements.
- **Some soft parts still touch or dip into bone** by a few millimetres, mostly where a muscle attaches or a vessel or nerve passes through a canal in the skull.
- **Not shown:** the inner and middle ear and the atlas's kidney model (their licences do not allow commercial use; the kidneys come from BodyParts3D), the omenta, the pleura, the sheets of fascia that would hide what they wrap, and the nuclei and tracts inside the spinal cord.

## His body

1. `scripts/v2/export-atlas.py` exports every structure of the atlas, unchanged.
2. `scripts/v2/bodyparts3d.py` reads BodyParts3D.
3. `scripts/v2/prepare.py` chooses what is shown, names it, and corrects the atlas. Each correction is listed there with its reason. Examples: jaw-joint ligaments labelled with the wrong side, a membrane of the larynx with the wrong name, and parts left out of place. It also joins the atlas's 250 patches of skin into one surface and leaves out their inner lining.
4. `scripts/v2/press.py` moves soft parts that run through a bone to the outside of it. A move that would distort the part is refused.
5. `scripts/v2/pack.mjs` simplifies the meshes and writes the files the page loads. Tendon and cartilage keep a paler tone.

## Her body

`scripts/body/build-female.mjs` reshapes his body to her skin, as described in [how version 1 is made](how-it-is-made.md). With `BODY_SITE=v2` it also does the following:

- **Joints:** every bone keeps its shape, and the bones are then settled together so each joint meets as it does in him. Before this step joints were up to 1.7 cm out. The bones of her hands and feet are settled the same way.
- **Legs:** the MakeHuman outline gives her a short shin and a tall foot. Both are corrected to the shares of height they have in him, so her shin is 82% as long as her thigh bone.
- **Face:** the teeth stay in their row and move with the jaw, her lips rise over them, and the eyelid muscles are laid between the eyeball and the skin.
- **Pelvis:** her bladder is smaller than his, and vessels, nerves, ovaries and the sigmoid colon are pressed clear of bone. Her anal canal lies 0.8 cm further forward than his, to where a woman's is. His testicular vessels, which start the same way, end at her ovaries.
- **Bowel:** the small bowel keeps its coils whole.

## Rebuilding

It takes about 4 minutes on a 32-core Linux machine, after the export. The Python steps start their workers by forking, so they do not run on Windows. Python needs `numpy`, `scipy` and, for the export, `bpy` 4.5; `render.py` needs `vtk`; `audit.py` needs `trimesh` and `rtree`. `PYTHON` names that Python.

```bash
mkdir -p build
node scripts/body/export-pelvic-detail.mjs
python scripts/v2/export-atlas.py "<Z-Anatomy folder>/Startup.blend" build
python scripts/v2/bodyparts3d.py "<models folder>" build
python scripts/v2/prepare.py build
node scripts/v2/pack.mjs build/male site/v2/data/male/
BODY_SITE=v2 node scripts/body/clothing.mjs male "<models folder>"
BODY_SITE=v2 PYTHON=python node scripts/body/build-female.mjs "<models folder>" "<female-reproductive-3d-models folder>"
```

To check the files the page loads:

```bash
BODY_SITE=v2 node scripts/v2/unpack.mjs female build/built-female
python scripts/v2/audit.py build/built-female buried pairs repeats
python scripts/v2/render.py build/built-female <views.json> <pictures folder>
BODY_SITE=v2 npm run serve:body
BODY_SITE=v2 npm run test:body
```

## Narration

`scripts/v2/keep-audio.mjs` copies the version 1 recordings whose words did not change. The lines that were rewritten have no voice yet; the page shows their words. `audio/manifest.json` lists them under `silent`. `BODY_SITE=v2 node scripts/body/make-audio.mjs` records them, with a paid service.
