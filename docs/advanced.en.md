[中文](advanced.md)｜English

# Fixing parts

Parts made by the AI are often out of place, the head may be tilted, or an iris may not match the original. These four commands can fix some of that without asking the AI to redraw.

Split the illustration first by following the [tutorial](tutorial.en.md). You will need `backhair` for the back hair. Use the other three only in the situations below. If everything looks fine, skip them.

| Situation | Command |
|---|---|
| A part is slightly off from the original | `align` |
| The head is tilted and the eyes are at different heights | `straighten` |
| You want the AI to complete the back hair | `backhair` |
| The shape or pattern of an iris does not match the original | `eyes` |

## Recommended order

If you need all four, use this order. If you only need one or two, skip the rest.

1. Split every part **except the back hair**, and run `key` to save them to `parts/`
2. `align` to fix positions
3. `straighten` to level the head
4. `backhair` to create the back hair reference. Ask the AI to complete it, save the result as `raw/back hair.png`, and run `key` again
5. `init` to create `layers.json`, then check the layer order
6. `eyes` to fix the irises
7. `build` to create the PSD, then look at the comparison

Do the back hair after straightening. Otherwise the AI will draw it to match the tilted head.

`init` does not overwrite an existing `layers.json`. If you already have one, open it and look for `"back hair"`. If it is not there, add the line `"back hair",` right after the `[`.

With large images, a command may take about a minute.

## Undoing changes

`align`, `straighten` and `eyes` change the images in `parts/` directly, and back up the old files first:

```
my_character/backup/
├── 01-align/         files from before the first align
├── 01-straighten/    files from before the first straighten
└── 02-align/         files from before the second align
```

To undo, copy the **contents** of that folder back into `my_character/` and choose to replace. The backup from `straighten` also contains `reference.png`. Restore it together with `parts/`.

If you ran several commands, undo them one at a time, starting with the last. Each command has its own numbering, so the numbers do not show the overall order. Check when the folders were modified instead.

Parts made after straightening, such as `back hair.png`, are not in the `straighten` backup, so their angle will no longer match once you undo it. Delete them from `parts/` and make them again.

## align: move parts back into place

```
python kit.py align my_character
```

It compares each part with the original and moves any that are off. The messages look like this:

```
face: position is fine
topwear: moved 14 px left, 9 px down
[note] Could not tell whether these are in the right place, so they were not moved. Check them yourself: eyebrow-l, eyebrow-r, mouth, nose
```

- **It only moves parts. It does not scale or rotate them.** If the size is wrong, ask the AI to redraw the part, or resize it yourself.
- **"Could not tell" does not mean something is wrong.** Eyebrows, eyes, noses and mouths are too small, and the neck is often covered. The tool leaves a part alone when it is not sure. Lay these over the original in a drawing program and check.
- **It does not move parts that are far off.** It only searches within 3% of the image width, for example 54 pixels for an image 1800 pixels wide. Beyond that you will see "Could not tell" or "is off by more than … px". Move the part yourself or split it again.

## straighten: level the head

PSD2Live needs an upright head to get the mouth and head turns right. This command rotates `reference.png` and all the parts together, so you do not have to split them again.

```
python kit.py straighten my_character
```

It measures the angle from the heights of the two eyes. Everything above the chin rotates fully, the rotation fades out down the neck, and the body does not move.

```
Rotated 4.9 degrees, still tilted 0.0 degrees
```

Then open `reference.png` and `parts/` and check three things:

- Is the head upright? The measurement is unreliable if the eyes were drawn at different heights on purpose
- Are the neck and collar distorted?
- Were the hair or headwear cut off by the edge of the image? If that may have happened, you will see "touches the edge of the image after rotating". Undo, add a margin of the same width around the original and **every** part, and run it again. If you only widen the original, the command stops because the sizes differ

If the angle is wrong, **undo first**, then set it yourself. Use a positive number if the eye on the right side of the image is lower, and a negative number if it is higher:

```
python kit.py straighten my_character --angle 5
python kit.py straighten my_character --angle -5
```

Run only one of these. If "still tilted" gets larger, the sign was wrong. Undo and run the other one.

The chin position is taken from the bottom edge of the `face` layer. If `face` includes the neck, or there is no `face`, give the distance from the top of the image to the chin in pixels. In Microsoft Paint, open `reference.png` and point at the chin. It is the second number at the bottom left. 1200 is only an example:

```
python kit.py straighten my_character --chin 1200
```

Also good to know:

- Tilts under 0.5 degrees are left alone. Above 15 degrees the command stops, and you should use an image with a straighter head
- From then on, give the AI the **new** `reference.png`. On Google Drive, upload the new image to the folder and update the link in your prompts
- The old images in `raw/` are still tilted. Move them somewhere else so they are not used again by accident

## backhair: create a back hair reference

If you simply ask the AI for the back hair, it often draws the bangs too. This command paints everything except the back hair magenta, so the AI only sees the back hair.

```
python kit.py backhair my_character
```

The result is saved as `my_character/back_hair_visible.png`. Nothing in `parts/` changes. If this file already exists, the command stops and does not overwrite it. To redo it, delete or rename the file first.

Open it and check. If clothes or accessories remain, that part has usually not been split yet, or was drawn smaller than in the original. Paint it over with magenta #FF00FF, or split the part and run the command again. Also paint over any white background left between strands of hair.

Put this image in the Drive folder too and copy its link. Then open Gemini on the web → new chat → switch to **Task** → choose **Neon**, and paste:

```text
First open these two images:
Image 1 (the character illustration): [Google Drive link to reference.png]
Image 2 (the visible back hair): [Google Drive link to back_hair_visible.png]

Image 1 is the character illustration. Image 2 keeps only the visible back hair. Magenta marks areas that are covered or empty.
Complete the back hair from image 2. Output only the back hair.
- Fill in hair wherever it is covered by the head, face or body, with no holes in the middle
- Do not change the visible hair. Keep its position, size, colors and lines as in the original
- Do not draw the bangs, face, ears, headwear or clothes
- The canvas must be exactly the same size as the original. Do not center, enlarge or move anything
- The background must be a truly transparent PNG, with no white background, checkerboard or shadow

When finished, save the image to this Google Drive folder: [Google Drive link to the folder]
Name it back hair.png and tell me the file name once it is saved. If you cannot save it, say so and show the image here.
```

**Short hair:** Only two small tufts beside the neck may be visible, and the AI cannot tell the full shape from those. Add a line like this below "Do not change the visible hair", adapted to your character. We tried this once in Chinese and once in English on the same short bob, and the first image was usable both times:

```text
- This is [a short black bob], and the only visible back hair is [two small tufts beside the neck]. Complete it as one solid piece: up to the top of the head, no wider than the outer edge of the hair in the original, and ending at the same height as the back hair in the original. Do not make it longer
```

Without Google Drive, attach the two images in order, paste only the middle section, and download the result yourself.

If you cannot get a transparent background, replace the background line with "Fill the background with pure magenta #FF00FF". Do not use magenta for purple or pink hair. See the [splitting prompts](../prompts/split_parts.en.md#if-the-background-is-not-transparent-use-magenta).

Hazel's current back hair was made this way. We tried the Chinese version of the prompt once with Task mode (Neon) in Gemini on the web, and the first image was usable. The visible hair had barely changed, and the background was truly transparent. The filled-in area has fewer lines and looks a little flat. It is normally hidden by the head and body, so you can usually leave it. If it shows when the head turns, continue in the same chat:

```text
The [lower middle] of the back hair has too few lines. Add strand lines that follow the direction and thickness of the hair on both sides. Do not change anything else, and keep the background transparent.

Start from the back hair.png you just made. Save the result to the same Google Drive folder as back hair-2.png. Do not overwrite the original.
Tell me the file name once it is saved. If you cannot save it, say so and show the image here.
```

We tried this once on Hazel too. The lower middle gained more strands, they flowed naturally, and the background stayed transparent. But lines were also added to the visible hair on both sides, so it differed more from the original, and it looked no better than the first image when the model turned its head. If the first image is fine, skip this step. If the second looks less like the original, use the first.

When you have the image, lay it over the original first and check that the visible hair has not shifted. Then save it as `raw/back hair.png` and run `key`. If `parts/` already has a `back hair.png`, delete it first, or it will be skipped.

## eyes: fix irises from the original

Irises are where differences are easiest to notice. This command puts the visible parts of the original back into the iris, then fills the covered areas with nearby colors.

```
python kit.py eyes my_character
```

You need `layers.json` first. Each eye needs both an `irides` and an `eyewhite` layer. A side that is missing one is skipped.

```
Iris on the left side of the image: fixed. Difference from the reference went from 44% to 3%
Iris on the right side of the image: matches the reference, not changed
```

| Message | Meaning |
|---|---|
| matches the reference, not changed | The visible area differs by less than 30%, so no fix is needed |
| too covered, or too close to the eye white color | The shape is not clear enough. Ask the AI to redraw the iris, or fix it yourself |
| the automatic fix was not better | Generate the iris again |

**Always zoom in and check afterwards.** The percentage only covers what is visible in the original:

- Areas covered by the bangs or eyelids are filled with nearby colors. Pupils and patterns cannot be recovered, and you may notice this when the irises move
- A pale edge of 1 to 2 pixels may remain around the eye. Do not thicken the eyelashes or eyeliner to hide it. When we tried, broken lines appeared when the eyes closed, and the closed shape of the other eye could change too

## Final check

```
python kit.py build my_character
```

See whether there is less red in `out/compare.png`, then generate the model again and go through the movements in [step 7 of the tutorial](tutorial.en.md#7-check-the-movement). Pay special attention to closed eyes and head turns.

These four commands were mainly tested on the example character, Hazel. `backhair` and `eyes` were also tried on one short-haired character. Results may differ with other art styles.
