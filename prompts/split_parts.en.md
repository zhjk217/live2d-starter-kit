[中文](split_parts.md)｜English

# Splitting prompts

Split one part at a time. Always work from the original image, never from the previous result.

The main method uses Task mode in Gemini on the web together with Google Drive. Gemini reads the original from Drive and saves the finished image back. The back hair of the example character, Hazel, was made this way. If you do not have Task mode, use the [fallback](#fallback-without-google-drive) below.

We tested four of the English prompts once each on a short-haired character: the irises, the back hair, the upper eyelashes and the lower eyeliner. The first image of each was usable, truly transparent, and the same size as the original. The other English prompts have not been tested. The results described on this page come from the Chinese version.

## Setup (once)

1. Create a folder in Google Drive and put `reference.png` in it
2. Copy two links: one to `reference.png` and one to the folder
3. In [gemini.google.com](https://gemini.google.com), open the page for customizing Gemini from the sidebar, go to its connectors (also called connected apps), and make sure Google Workspace is installed. We only checked this in the Chinese interface, so the English names may differ slightly

If you do not want your character to be public, keep Drive sharing set to **Restricted** and use the same Google Account for everything. With "Anyone with the link", anyone who gets the link can see the image.

## For each part

1. Open Gemini on the web and start a **new chat**
2. Below the text box, switch from Chat to **Task**
3. Choose the **Neon** model. If it is not in the menu, use the default
4. Paste the prompt below, replace the text in [brackets], and send it
5. Check in the Drive folder that the image was really saved, download it to `raw/`, and run `python kit.py key my_character`

```text
Open this character illustration directly and complete the task in one go. Do not ask me any questions along the way:
[Google Drive link to reference.png]

Use Nano Banana 3 to create 1 image showing only [PART]. Do not draw any other part.
- The background must be a truly transparent PNG, with no white background, checkerboard or shadow
- The canvas proportions and the position and scale of the part must be exactly the same as in the original. Do not center, enlarge or move it
- Keep the lines, colors and art style of the original. Do not redesign anything
- [WHAT TO FILL IN]

When finished, save it as a PNG at the highest resolution, named [FILE NAME], in this folder:
[Google Drive link to the folder]
Then report the file name and pixel size.
If you cannot read the original or save to Google Drive, say which step failed. Do not pretend the file was saved.
```

For example, for the irises, [PART] is "both irises, left and right", [WHAT TO FILL IN] is "Complete the areas covered by the eyelids and hair so that each iris is a full circle", and [FILE NAME] is `irides-lr.png`. For other parts, use the table below.

**Check every image:**

- The file must end in `.png`. A `.jpg` has no transparent background
- The proportions must match the original
- Lay the part over the original in a drawing program and check its shape, size and position. Do this even if Gemini says it lines up exactly

We split a whole new character this way, 14 part images in total. All of them were truly transparent and the same size as the original. But the bangs had to be redrawn once to cover the roots of the side hair, and the lines around the eyes had to be moved to different layers. Not every image will be usable as is, so check each one.

**Requirements:** You must be 18 or over to use Nano Banana 3 and Task mode. Task mode also needs a personal Google Account with History turned on, and is not available in the European Economic Area, Switzerland, the United Kingdom or Nigeria. Neon usually needs Google AI Pro or Ultra. The number of images per day depends on your plan and can change. Button names may change too, so go by what you see on screen. See Google's help pages on [image generation](https://support.google.com/gemini/answer/14286560?hl=en) and [Task mode](https://support.google.com/gemini/answer/17094507?hl=en).

## Parts table

Include the "Do not draw…" text in the prompt too. Without it, the AI often draws the neighboring parts as well.

| File name | [PART] | [WHAT TO FILL IN] |
|---|---|---|
| `back hair.png` | the back hair behind the head | **Do this last**, with its own prompt. See [Back hair comes last](#back-hair-comes-last) |
| `neck.png` | the neck | Extend it up behind the face and down inside the clothes. Do not draw the face or clothes |
| `topwear.png` | the top | Complete the areas covered by hair and arms. Do not draw the neck, arms or hair |
| `bottomwear.png` | the pants or skirt | Complete the areas covered by the top and arms, and extend it up inside the top. Do not draw the top or hands |
| `handwear-r.png` | the arm on the left side of the image | Extend it up into the shoulder |
| `handwear-l.png` | the arm on the right side of the image | Extend it up into the shoulder |
| `ears-r.png` | the ear on the left side of the image | Complete the area covered by hair so that the whole ear is visible |
| `ears-l.png` | the ear on the right side of the image | Complete the area covered by hair so that the whole ear is visible |
| `face.png` | the face without any features | Fill the areas covered by the bangs, eyes, nose and mouth with skin. Complete the forehead, and leave no shadow from the bangs. Keep the eyelid creases on the face. Do not draw the neck or hair |
| `nose.png` | the nose | Nothing to fill in. Draw both the line and the shading of the nose. Do not draw the skin of the face |
| `mouth.png` | the open mouth, including the inside and the tongue | If the mouth is closed in the original, draw it naturally open in the same place. Do not draw the skin of the face |
| `eyewhite-r.png` | the eye white on the left side of the image | Fill in the area covered by the iris, and extend it slightly outward |
| `eyewhite-l.png` | the eye white on the right side of the image | Fill in the area covered by the iris, and extend it slightly outward |
| `irides-r.png` | the iris on the left side of the image | Complete the area covered by the eyelid so that it is a full circle |
| `irides-l.png` | the iris on the right side of the image | Complete the area covered by the eyelid so that it is a full circle |
| `eyelash-r.png` | the upper eyelashes and upper eyeliner on the left side of the image | Complete the areas covered by hair. **Do not draw the eyelid crease or the lower eyeliner** |
| `eyelash-l.png` | the upper eyelashes and upper eyeliner on the right side of the image | Complete the areas covered by hair. **Do not draw the eyelid crease or the lower eyeliner** |
| `eyewhite line-r.png` | the lower eyeliner on the left side of the image | Nothing to fill in. Draw only the line along the bottom of the eye. Skip this if the original has none |
| `eyewhite line-l.png` | the lower eyeliner on the right side of the image | Nothing to fill in. Draw only the line along the bottom of the eye. Skip this if the original has none |
| `eyebrow-r.png` | the eyebrow on the left side of the image | Complete the areas covered by hair |
| `eyebrow-l.png` | the eyebrow on the right side of the image | Complete the areas covered by hair |
| `front hair.png` | the bangs in front of the forehead | Draw them from the roots at the very top of the head down to the tips, with no holes, and wide enough to cover the roots of the side hair on both sides. Do not draw the side hair, back hair or face |
| `front hair side-r.png` | the side hair on the left side of the image | Extend the roots behind the bangs. Do not draw the bangs or back hair |
| `front hair side-l.png` | the side hair on the right side of the image | Extend the roots behind the bangs. Do not draw the bangs or back hair |
| `headwear.png` | the headwear | Nothing to fill in |

**Left and right are easy to mix up:** `-l` and `-r` in the file names are the character's own left and right. The character faces you, so `-l` is on the right side of the image and `-r` is on the left.

**You can draw a left and right pair together:** for example, set [PART] to "both irises, left and right" and save the image as `irides-lr.png`. `key` splits it into `irides-r` and `irides-l`. The size and style are more likely to match this way. Leave a gap between the two.

**The lines around the eyes go in three places:** the upper lashes in `eyelash`, the eyelid crease in `face`, and the lower eyeliner in `eyewhite line`. If all three are in `eyelash`, gaps and doubled lines tend to appear when the eyes close. We sent the "Do not draw the eyelid crease or the lower eyeliner" wording and the separate lower eyeliner prompt once each in Chinese and in English, and the three kinds of lines came out separated both times. If the AI still draws them together, separate them in a drawing program.

**Do not name animal ears `ears`:** use `headwear ear right` (left side of the image) and `headwear ear left` (right side of the image). Otherwise they turn semi-transparent when the head turns.

Skip any part your character does not have. For extra parts, see the [PSD2Live layer naming table](https://github.com/tsunehimatoi/psd2live/blob/HEAD/docs/en/spec/PSD_LAYER_SPEC.md).

## Optional: several images at once

If there are many parts, you can list several images in one prompt. We tried 3 to 5 transparent images at a time, and each was saved separately. Split the face and irises on their own first, make sure the style is right, then group the rest, for example:

- Eye whites, eyelashes, lower eyeliner, eyebrows, nose
- Mouth, top, pants or skirt, arms
- Neck, bangs, side hair

Use this whole prompt. You do not need the earlier one:

```text
Open this character illustration directly and complete the task in one go. Do not ask me any questions along the way:
[Google Drive link to reference.png]

Use Nano Banana 3 to create [3] separate images, one after another. Each image shows only one part. Do not combine them.
Start from the original every time. Do not build on the previous result.
Rules for every image:
- The background must be a truly transparent PNG, with no white background, checkerboard or shadow
- The canvas proportions and the position and scale of the part must be exactly the same as in the original. Do not center, enlarge or move it
- Keep the lines, colors and art style of the original. Do not redesign or beautify anything, and do not add gloss

1. File name [neck.png]: [The neck. Extend it up behind the face and down inside the clothes. Do not draw the face or clothes]
2. File name [front hair.png]: [The bangs in front of the forehead. Draw them from the roots at the very top of the head down to the tips, with no holes, and wide enough to cover the roots of the side hair on both sides. Do not draw the side hair, back hair or face]
3. File name [headwear.png]: [The headwear]

Save all of them as PNG at the highest resolution, using the file names above, in this folder:
[Google Drive link to the folder]
Then report the file name and pixel size of each image.
If you cannot read the original or save to Google Drive, say which step failed. Do not pretend the files were saved.
```

## Back hair comes last

When the AI draws the back hair, it often draws the bangs too. Once every other part is split, run `python kit.py backhair my_character` to create an image with only the back hair. Put it in the Drive folder too, and ask the AI to complete the missing areas. The prompt and steps are in [Fixing parts](../docs/advanced.en.md#backhair-create-a-back-hair-reference).

## What to say when something is wrong

Change one thing at a time, and say what must stay the same. Describe a visible result, such as "lines as thick as in the original", not "more natural". Say "left side of the image" and "right side of the image".

Continue in the same chat. With Google Drive, add this after each request so the earlier image is not overwritten:

```text
Start from the [irides-lr.png] you just made. Save the result to the same Google Drive folder as [irides-lr-2.png]. Do not overwrite the original file.
Tell me the file name once it is saved. If you cannot save it, say so and show the image here.
```

To use the new image:

1. Change the file name back to the original one (for a left and right pair, for example, `irides-lr.png`) and save it to `raw/`, replacing the old one
2. Delete the old images of the same part from `parts/`, for example `irides-l.png` and `irides-r.png`. Otherwise `key` skips it
3. Run `python kit.py key my_character` again

**The position or size is off**

```text
The canvas size and the position and scale of the part must be exactly the same as in the original. Do not center, enlarge or move it. Do not change anything else.
```

**It drew other parts too**

```text
Keep only [the irises]. Make [the eyelashes, eye whites and skin] fully transparent. Do not change the position, size or color of [the irises].
```

**The style changed** (attach the original, plus a close-up of that area)

```text
The first image is the original. The second is a close-up of [PART]. Redraw it with the line thickness, colors and coloring style of the close-up, and the position and size of the original.
```

**Covered areas were not filled in** (say where, and how far)

```text
Draw [the forehead behind the bangs] too. Fill it with [skin] all the way up to [the hairline]. Do not change what is already drawn.
```

**The background is not transparent** (if one try does not fix it, switch to magenta)

```text
Change only the background. Make all of it truly transparent and output a PNG, with no white background, checkerboard or shadow. Do not change the part.
```

With a magenta background, replace "transparent" in these requests with "pure magenta #FF00FF".

**Still wrong after two tries:** do not keep going in the same chat. Start a new one, switch to Task, choose Neon, and paste the full prompt again (with the fallback, attach the original again). Write what to watch out for directly in the prompt.

## If the background is not transparent: use magenta

If you get a white background, a gray and white checkerboard or a JPG, first try the request above for a background that is not transparent. If that fails, replace the background line in the prompt with this one, generate a new image, and save it to `raw/` as usual. `key` removes the magenta:

```text
- Fill the background with pure magenta #FF00FF, with no gradient, shadow or checkerboard
```

Do not use magenta for purple, pink or magenta parts. Those areas will turn semi-transparent.

## Fallback: without Google Drive

If you do not have Task mode, cannot save to Drive, or want to use another image AI, upload and download the images yourself:

1. Start a new chat and attach `reference.png`
2. Paste the prompt below
3. Hover over the generated image and click **Download full size**. Do not take a screenshot or save the preview
4. Rename the file to match the parts table, save it to `raw/`, and run `python kit.py key my_character`

```text
This is a character illustration. Output only [PART]. Do not draw any other part.
- The background must be a truly transparent PNG, with no white background, checkerboard or shadow
- The canvas proportions and the position and scale of the part must be exactly the same as in the original. Do not center, enlarge or move it
- Keep the lines, colors and art style of the original. Do not redesign anything
- [WHAT TO FILL IN]
```

## Optional: ask the AI for a parts list

If your character has an unusual design and you are not sure what to split, attach the original and ask first:

```text
This is a character illustration. I want to split it into layers for Live2D.
List the parts that need to be separated, ordered from back to front, and explain which areas of each part are covered and need to be filled in.
List left and right pairs separately, described as "left side of the image" and "right side of the image".
Do not generate any images yet.
```
