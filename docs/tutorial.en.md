[中文](tutorial.md)｜English

# Tutorial

For your first character, choose a simple front-facing half-body design, for example with short hair and no headwear. If you do not want to do the arms and lower body, crop the illustration at the chest. That leaves far fewer parts.

## 1. Prepare the illustration

### Requirements

- Front view, with no hair, headwear or hands touching the edge of the image. Fill in anything that was cut off before you start splitting
- The head is upright and both eyes are at the same height. If the head is tilted, rotate it in a drawing program first, or the tools will place the mouth crooked. If you only notice after splitting, use `straighten`, described in [Fixing parts](advanced.en.md)
- At least 1700 pixels wide. Do not use a screenshot
- Both eyes are open and not covered by hands or props
- There is a gap between the arms and the body
- You drew it yourself, or you have permission to modify it

### What makes it easier to split

You can still use an illustration that does not meet these, but there will be more to fill in, and clean cutouts will be harder.

| The illustration | Otherwise |
|---|---|
| Even lighting, with no hair shadows on the face or clothes | The shadows stay in place while the hair moves |
| Long hair falls behind the shoulders, not over the chest and arms | You have to fill in all the covered clothing |
| The bangs stop above the eyebrows and do not cover the eyes | The AI has to guess the covered parts of the eyes, and gray patches may appear at the corners |
| Some neck is visible between the chin and the collar | Seams show more easily when the head turns or tilts down |
| Hair and skin have distinct colors and clear outlines | Cutout edges are often messy |
| Simple accessories, with no thin chains, ribbons or sheer fabric | Tiny pieces are the hardest to cut out |

The bangs of the example character, Hazel, cover her eyes, and her long hair falls over her clothes, so she is harder to split. Choose something simpler for your first character.

### No illustration yet: ask the AI to draw one

Open a new chat in Gemini on the web, switch to Task mode, and choose Neon. Paste this and replace the text in [brackets]. Ask for three different characters, then pick the one that is easiest to split:

```text
Complete this task in one go. Do not ask me any questions along the way.
Use Nano Banana 3 to create 3 separate character illustrations, one character per image. Do not combine them into one image.

Rules for every image:
- Japanese cel-shaded anime style, clean lines with varied thickness, only one or two flat shadow tones. No painterly rendering, glossy highlights or soft focus
- Front-facing half body, head upright, both eyes at the same height and open
- All hair and both hands inside the frame, with empty space on all sides
- Arms hanging naturally with a gap between them and the body, nothing in the hands
- Even lighting, no hair shadows on the face, neck or clothes
- Bangs stop above the eyebrows; hair does not cover the chest or arms; some neck is visible
- Hair, skin and clothes in distinct colors with clear outlines
- No thin chains, ribbons or sheer fabric
- Pure white background, no floor, shadow or text
- 3:4 portrait

1. [A girl with a short black bob, a dark green hoodie, black pants and sleepy eyes]
2. [Description of the second character]
3. [Description of the third character]

Save all of them as PNG at the highest resolution, named character_01.png, character_02.png and character_03.png, in this folder:
[Google Drive link to the folder]
Then report the file name and pixel size of each image. If you cannot save to Google Drive, say so. Do not pretend the files were saved.
```

Check the results against the lists above. Ours came out at 1752×2336, which is large enough. Rename the one you pick to `reference.png`. You will need it in the next step.

### Already have an illustration: ask the AI for an easier version

If your illustration is hard to split, have an image AI adjust it first. Open a new chat in Gemini on the web, attach the original, and paste this. Delete the line for anything you want to keep:

```text
This is a character illustration. Redraw it so that it is easy to split into layers for Live2D.
Keep these unchanged: face, eyes, hair color, outfit design, color scheme and art style.
Change these:
- Front-facing half body, head upright, both eyes at the same height and open
- All hair, headwear and hands inside the frame, with empty space on all sides
- Arms hanging naturally at the sides with a gap between them and the body, nothing in the hands
- Even lighting, no hair shadows on the face, neck or clothes
- Bangs stop above the eyebrows and do not cover the eyebrows or eyes
- Long hair falls behind the shoulders, not over the chest or arms
- Some neck is visible between the chin and the collar
- Every part has clear outlines
- Remove thin chains, ribbons and sheer decorations
- Pure white background, no floor, shadow or text
```

Check the new image against the lists again, and make sure it is still your character. When you are happy with it, save it as `reference.png`. Use only this image from now on, and do not mix it with the old one.

## 2. Create the folder

```
my_character/
├── reference.png     the original image
├── raw/              put the images from the AI here
└── parts/            processed parts are saved here
```

The background of `reference.png` must be transparent or pure white.

Give each character its own folder. If `my_character` already holds another character, use a new folder name, and use that name in all the commands below. Otherwise old files will be overwritten or mixed in.

## 3. Split the illustration

Split one part at a time using the [splitting prompts](../prompts/split_parts.en.md). The file name becomes the layer name. That page also covers what to say when the AI gets something wrong. The steps are the same for every part:

1. Put `reference.png` in a Google Drive folder (only once)
2. Gemini on the web → new chat → switch to **Task** → choose **Neon** (or the default model if you do not have it)
3. Paste the prompt with the Drive links to the original and the folder. Gemini reads the image, draws with Nano Banana 3, and saves the result to the folder
4. Make sure the image was really saved, then download it to `raw/`

Leave the back hair for last. Once every other part is split, run `python kit.py key my_character`, then `python kit.py backhair my_character` to create a reference image, and ask the AI to complete it. See [Fixing parts](advanced.en.md#backhair-create-a-back-hair-reference).

If you do not have Task mode or do not want to use Google Drive, upload the original and download the results yourself. That prompt is on the same page.

- Ask for a PNG with a transparent background first. Only switch to magenta if you get a white background or a drawn checkerboard
- Save both kinds to `raw/`. The next step handles them automatically
- Left and right pairs (irises, eyebrows and so on) can go in one image. End the file name with `-lr`, for example `irides-lr.png`, and the next step splits it into two files. Then open `parts/` and check that both sides are there

Start with just two parts, the face and one iris. Check the size, position and style before splitting the rest.

Images from the AI are usually smaller than the original. Images in `raw/` are scaled to match automatically, but the proportions must be the same. If you put images directly in `parts/`, resize them yourself.

Differences are easiest to notice in the eyes. Zoom in on the original first and see whether it has pupils and highlights. Where you can, cut the visible areas straight from the original and use the AI version only for the covered areas. Do not leave the shadow of the bangs in `face`, or it will stay in place while the hair moves.

## 4. Remove backgrounds and check the PNGs

The first command scales the images in `raw/` and saves them to `parts/`. It keeps transparent backgrounds and removes magenta ones. Skip it if you put all the images in `parts/` yourself:

```
python kit.py key my_character
python kit.py init my_character
python kit.py check my_character
```

Open `my_character/layers.json` and check that the layers go from back to front. To fix the order, move the line. Make sure every line ends with a comma except the last.

If you add a part or rename a file later, delete `layers.json` and run `init` again, or add the line yourself.

| Message | What to do |
|---|---|
| No transparent background, or the background was not removed | Ask the AI for a truly transparent PNG. If that fails, use magenta. Put it in `raw/`, delete the old image in `parts/`, and run `key` again |
| The background is neither transparent nor magenta | Ask the AI for a transparent background. If that fails, use pure magenta #FF00FF with no gradient |
| Cannot split | Erase stray specks, or ask the AI to draw the two sides as separate images |
| Part of the image became semi-transparent | This happens to purple or pink parts. Use a transparent background, or remove the background yourself |
| Different size from the reference | Resize it to match the original. If the position is off, split it again |
| Left and right are swapped | Swap the `-l` and `-r` file names |
| Not a recommended layer name | Use the file names in the prompt table, or assign the part in PSD2Live later |

## 5. Create the PSD

```
python kit.py build my_character
```

Open `my_character/out/compare.png`. From left to right, it shows the original, the stacked parts, and the differences in red.

- Red around the whole edge of a part: the position or size is off
- A large red area: the order is wrong, or a layer is missing
- Scattered red dots: the lines differ slightly, which is usually fine

Lines redrawn by the AI are never identical, so a difference of about 5% is normal. Above 8% you will see "Too different from the reference", but the PSD is still created.

**Look at the comparison even if it passes.** The eyes and mouth are so small that the number barely changes even when they are in the wrong place.

If a part is out of place, the head is tilted, or an iris does not match the original, try [Fixing parts](advanced.en.md) before splitting again.

## 6. Generate the model

Button names below are from PSD2Live 4.1.4.

1. Open PSD2Live, click **Open** on the home screen, and choose `my_character/out/character.psd`.
2. Five steps are listed at the top: **Mode → Split → Mesh → Preset → Face Style**. For your first model, keep the defaults and click **Next** at the bottom right each time. On **Preset**, **Next** only becomes available after the preview finishes.
3. On the last step, **Face Style**, click **Finish**. Do not use **Export model now** on that page yet, because there is one more setting to change.
4. If the bangs cover the eyes, turn off the setting that shows the eyes through the bangs, or gray patches may appear at the corners of the eyes. In the **Presets** panel at the top right, under **Eyes and brows**, find **Through the bangs** and clear its checkbox.

There are two items called **Through the bangs**. Turn off the upper one, just below **Brows · Stylized brows**. The other one, above **Brow shapes**, controls the eyebrows. If you are not sure, click the name and read **Info** on the right. The one for the eyes mentions eye whites.

You now have meshes, head turns, blinking, mouth shapes and hair movement. Press `F1` for the built-in help.

You can also create a `.moc3` from the command line. Download the version with `headless` in its file name. `p2l` is in the `bin` folder after you unzip it:

```
p2l --input my_character/out/character.psd --output my_character/out/model --no-see-through-eyes
```

`--no-see-through-eyes` does the same thing as item 4 above.

## 7. Check the movement

| Movement | What to look for |
|---|---|
| Head left, right, up and down | Is the face distorted? Are there gaps between the hair and the face? |
| Blinking and moving the irises | Do the eyes close fully? Do the eyelashes break into pieces? Does the color underneath show beside the eye whites? |
| Opening the mouth | Are there holes inside the mouth? |
| Slowly moving the head | Does the hair sway naturally, or move like a stiff board? |

Some problems only need a different layer name, not a redraw. See the [FAQ](faq.en.md). If the color underneath shows, fill in the image and repeat step 5. Only adjust things in PSD2Live when a shape is distorted. Change one thing at a time and keep the previous version.

Aim for head turns of 30 degrees to each side first. To go further, you need to draw more of the side hair, the back of the head and the neck when splitting.

## 8. Play it

- **Just to view the model**: in PSD2Live, choose **File → Export → Runtime → PSD2Live runtime (.p2lrt)…** and click **Export**. By default the files go to `my_character/out/character-psd2live/character-p2lrt/`. Open them with [p2l-player](https://github.com/tsunehimatoi/p2l-player). Nothing else needs to be installed. The character's head follows the mouse, and `Tab` opens the parameter window. If you open a `.moc3` or `.model3.json` instead, you will see `Live2DCubismCore is not installed`, and you need to get Cubism Core from Live2D yourself by following its instructions.
- **Streaming**: in PSD2Live, choose **File → Export → Runtime → Cubism runtime (.moc3)…** (or press `Ctrl+G`), click **Export**, and add the result to VTube Studio. We have not tested this yet.
- **Your own website or program**: you can export PSD2Live's `.p2lrt` format.
