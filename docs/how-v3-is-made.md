# How version 3 is made

Version 3 (`site/v3/`) is the same website as version 2 with new bodies. Every bone, muscle, organ, vessel, nerve and the skin is our own model, written in code. No scan, downloaded model or other person's mesh is part of it.

## Why our own models

Versions 1 and 2 are built from the same free atlases, so they share the same faults: parts missing because of a licence, parts from different bodies that do not fit, and shapes nobody here could correct at the source. In version 3 each shape is a few lines of Python. A wrong shape is corrected by changing those lines and building again.

## How a shape is made

Each part is a formula that says how far any point in space is from the part's surface (a signed distance field). `scripts/v3/shapes.py` holds the building blocks: tubes that change width along a curve, lofts through cross-sections, sheets laid over other parts, and smooth joins and cuts. Because every part is a formula, one part can ask another where its surface is. A muscle is cut back where a bone is, a vessel is laid along the wall it runs on, and the skin is drawn over everything beneath it.

The body is measured in centimetres, with the feet at height 0, his left toward +x and his front toward +z. The left side is modelled and mirrored, except where the two sides differ.

| Files in `scripts/v3/` | What they model |
|---|---|
| `skull.py`, `trunkbones.py`, `armbones.py`, `legbones.py`, `ligaments.py` | Bones, teeth, cartilage, joints and ligaments |
| `trunkmuscles.py`, `headmuscles.py`, `armmuscles.py`, `legmuscles.py` | Muscles, tendons and the sheets around them |
| `brain.py`, `nerves.py`, `senses.py` | Brain, spinal cord, nerves, eyes and ears |
| `throat.py`, `heart.py`, `chest.py`, `abdomen.py`, `pelvis.py` | Organs |
| `arteries.py`, `veins.py`, `lymph.py` | Vessels, spleen, thymus, tonsils and lymph nodes |
| `face.py`, `handsfeet.py`, `skin.py`, `cloth.py` | The outside: face, hands, feet, skin, hair and clothes |
| `female.py` | Her proportions |

## Her body

Parts that are only hers (her pelvic organs, breasts, skin, face and hair) are modelled for her. Everything else is the same model as his, carried to her proportions by `female.py`: a table of widths, depths and heights for a woman about 160 cm tall, with one smooth change of shape through the whole body, so parts that fit in him fit in her.

## What the atlases were used for

Names, positions and sizes were checked against version 2's bodies, which come from [Z-Anatomy](https://www.z-anatomy.com), [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/), and for the female organs and skin the [Human Reference Atlas](https://humanatlas.io/3d-reference-library) and [MakeHuman](https://github.com/makehumancommunity/makehuman). The middle and inner ear are not in them, so those were made from published measurements alone. Pictures and cross-sections of ours were laid beside theirs to see what was wrong. A distance between two bones was measured in theirs to check ours. No shape was traced, sampled or fitted from their meshes, and nothing in `scripts/v3/` reads them except the checks (`compare.py`, `look.py`).

## How accurate is it?

Nobody with medical training has reviewed version 3. The checks below measure what a program can measure. They do not prove the anatomy is right, and mistakes will remain. It is not medical advice.

- `scripts/v3/compare.py` lists parts that are missing, out of place or the wrong size against version 2's body. It needs that body unpacked first (below).
- `BODY_SITE=v3 npm run test:body` checks sizes against published adult ranges, organs against bone, bone and muscle against the skin, and every page, story and animation.

## Rebuilding

Use a large Linux machine. The Python steps start their workers by forking, so they do not run on Windows. Python needs `numpy`, `scipy`, `scikit-image` and `matplotlib`; the pictures (`look.py`) also need `vtk` and `pillow`.

```bash
set -e
for sex in male female; do
  python scripts/v3/build.py build/v3 --sex $sex
  python scripts/v3/skin.py build/v3 --sex $sex
  node scripts/v3/pack.mjs build/v3 site/v3/data/ $sex
done
```

To compare a build with version 2's bodies:

```bash
for sex in male female; do
  BODY_SITE=v2 node scripts/v2/unpack.mjs $sex build/reference/$sex
  python scripts/v3/compare.py build/v3 build/reference --sex $sex
done
```

To look at one part while changing it:

```bash
python scripts/v3/build.py build/look --modules legbones --only "left femur"
python scripts/v3/look.py build/look femur.png
BODY_SITE=v3 npm run serve:body
```

Two things are kept as data instead of being worked out in every build. The path of the small bowel's coils is in `scripts/v3/abdomen_coil.txt`: a program laid it and it was then adjusted by hand, so it cannot be worked out again exactly. The other is the lines of the vessels.

Finding a way for every vessel round the bones, organs and muscles takes about 12 minutes, so the lines found are kept in `scripts/v3/vessel_lines.npz`. After changing the shape of anything a vessel passes, lay them again:

```bash
python scripts/v3/arteries.py again
```

## Narration

The words changed in version 2 still have no recording. The page shows them, and `audio/manifest.json` lists them under `silent`.
