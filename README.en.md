[中文](README.md)｜English

# Live2D Starter Kit

Turn one character illustration into a Live2D model that blinks, turns its head and has swaying hair. No Cubism Editor needed.

<img src="examples/hazel/demo.gif" alt="The separate parts come together into the example character Hazel, who then turns her head, talks and tilts her head with a smile" width="360">

This is the example character, Hazel. Once her 22 separate parts are built into a model, she can turn her head, talk, and tilt her head with a smile. The assembly sequence was edited separately to show the process.

## Who this is for

This is not the official Live2D workflow. Officially, you draw the character in layers and set up each movement by hand in Cubism Editor. Here, AI splits the illustration and the movement is generated automatically. That makes it easier to start, but the result is usually less detailed and less adjustable than a handmade model.

It suits people who want to try making a character of their own. For commissions, commercial work or large movements, use the official workflow.

## How it works

1. Split the illustration into part images with Gemini on the web, using Task mode and Google Drive. Other image AIs work too
2. Use `kit.py` to clean up and check the parts, stack them into a layered PSD, and compare it with the original
3. Generate the model with [PSD2Live](https://github.com/tsunehimatoi/psd2live), which is free and open source
4. Play it with [p2l-player](https://github.com/tsunehimatoi/p2l-player), also free and open source. You can also export `.moc3` for VTube Studio, but we have not tested that yet

## Working with Gemini

Images are passed back and forth through Google Drive, so you do not have to upload them again each time:

1. Put the original in Google Drive, and copy the links to the image and its folder
2. Open Gemini on the web, start a new chat, switch to **Task**, and choose the **Neon** model (or the default if you do not have it)
3. Paste the prompt with the links. Gemini reads the original, draws the part with Nano Banana 3, and saves it back to Drive
4. Download the image and check it. If something is wrong, say exactly what to change in the same chat, one thing at a time. If it is still wrong after two tries, start over in a new chat

For the full prompts, the requirements, and how to work without Google Drive, see the [splitting prompts](prompts/split_parts.en.md).

## Install

You need Python 3.11. On this page, click the green **Code** button, choose **Download ZIP**, and unzip it. If you use Git, you can run this instead:

```
git clone https://github.com/zhjk217/live2d-starter-kit.git
```

Then run this in the project folder:

```
python -m pip install -r requirements.txt
```

Finally, get the version for your system from the [PSD2Live downloads page](https://github.com/tsunehimatoi/psd2live/releases).

## Try the example first

```
python kit.py build examples/hazel
```

It worked if you see that `character.psd` was created with 22 layers. Expect a difference of about 5% from the original, because AI redrew the parts and the lines are not identical.

Open the PSD in PSD2Live, keep clicking **Next**, then click **Finish** to see the generated model. For details, see [step 6 of the tutorial](docs/tutorial.en.md#6-generate-the-model).

## Make your own character

Follow the [tutorial](docs/tutorial.en.md) step by step. The prompts for splitting the illustration are in [prompts/split_parts.en.md](prompts/split_parts.en.md). If you get stuck, see the [FAQ](docs/faq.en.md).

## Commands

| Command | What it does |
|---|---|
| `python kit.py key FOLDER` | Scales the images in `raw/` to the size of the original and saves them to `parts/`. Keeps transparent backgrounds and removes magenta ones |
| `python kit.py init FOLDER` | Guesses the layer order from the file names and creates `layers.json` |
| `python kit.py check FOLDER` | Checks the PNGs: size, transparency, and whether left and right are swapped |
| `python kit.py build FOLDER` | Runs the check, creates the PSD, and compares it with the original |

These commands fix parts. They change the images in `parts/` and back up the old files to `backup/` first (`backhair` only creates a new image):

| Command | What it does |
|---|---|
| `python kit.py align FOLDER` | Moves misplaced parts back to where they are in the original. Eyebrows, eyes, noses and mouths are usually too small to match, so check those yourself |
| `python kit.py straighten FOLDER` | Rotates the original and all parts together when the head is tilted |
| `python kit.py backhair FOLDER` | Creates `back_hair_visible.png`, which shows only the visible back hair, for the AI to complete |
| `python kit.py eyes FOLDER` | Rebuilds an iris from the visible parts of the original when the two differ too much. Covered areas are filled with nearby colors, but pupils and patterns cannot be recovered, so zoom in and check |

`straighten` measures the angle from the two eyes. You can also set it yourself, for example `--angle 5`. These four commands have only been tested on one or two characters, so open the images and check the results. For the recommended order, how to undo changes, and what the messages mean, see [Fixing parts](docs/advanced.en.md).

Messages appear in Chinese or English depending on your system language or region settings. If you get the wrong one, add `--lang en` or `--lang zh`.

## Known limits

- Only two characters have been built from start to finish: Hazel and a short-haired test character. Other art styles or hairstyles may run into problems not covered here.
- VTube Studio has not been tested.
- The target for head turns is 30 degrees to each side. The larger the angle, the easier it is to see seams.
- Thin strands separate from the main hair can be squashed into a line when the head turns. You can see this on Hazel at 30 degrees to one side. The animation above only turns to 18 degrees.
- Small parts such as the mouth and eyes often take the AI several tries.

## Credits

- Model and playback: [PSD2Live](https://github.com/tsunehimatoi/psd2live), [p2l-player](https://github.com/tsunehimatoi/p2l-player)
- Packages used by `kit.py`: [psd-tools](https://github.com/psd-tools/psd-tools), [Pillow](https://github.com/python-pillow/Pillow), [NumPy](https://github.com/numpy/numpy)
- The tutorial's list of what makes an illustration easy to split is partly based on [live2d-halfbody-skill](https://github.com/bellisji233/live2d-halfbody-skill)
- The images of Hazel were generated with image AI, then retouched

## License

- **Code, tutorials and prompts**: [MIT License](LICENSE). Free to use, modify and use commercially.
- **Example character Hazel** (`examples/hazel/`): [CC BY-NC 4.0](examples/hazel/LICENSE). You may use and modify it non-commercially with credit. Commercial use is not allowed. The illustration and parts were generated with image AI, then retouched.

PSD2Live, p2l-player and the image services have their own licenses. Exporting or playing `.moc3` files is also subject to Live2D's license terms. No official Live2D files are included here.

This project is not affiliated with Live2D Inc. "Live2D" and "Cubism" are trademarks of Live2D Inc.
