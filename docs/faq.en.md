[中文](faq.md)｜English

# FAQ

**Do I have to pay for anything?**
`kit.py`, PSD2Live and p2l-player are all free. For images, we suggest Task mode in Gemini on the web (Nano Banana 3), which has no separate API cost. We suggest the Neon model, which usually needs Google AI Pro or Ultra. Without it, use the default model or the fallback in the [splitting prompts](../prompts/split_parts.en.md). On the free quota, splitting everything may take several days.

**Can I split the illustration without AI?**
Yes. Drawing or cutting out the parts yourself is fine, as long as you end up with transparent PNGs of the same size. If you already have a layered PSD, open it directly in PSD2Live.

**The AI says the background is transparent, but it is not?**
Many image services can only output JPG, which has no transparency, and some draw a gray and white checkerboard into the image. First ask for a truly transparent PNG. If that fails, use pure magenta #FF00FF as the background, save the image to `raw/`, and run `python kit.py key my_character`. Purple, pink and magenta parts turn semi-transparent on magenta, so they need a transparent background, or you can remove the background yourself.

**A part from the AI is in the wrong place?**
Ask for it again and stress that the position and proportions must be exactly the same as the original. If that fails, move it back with `align`, described in [Fixing parts](advanced.en.md). Small parts it cannot match need to be aligned by hand over the original in a drawing program.

**The original has an open mouth. Why is the model's mouth closed?**
This is normal. The default pose has a closed mouth, and the mouth parameter opens it.

**The closed mouth line is broken or almost invisible?**
Start with a single `mouth` layer and let PSD2Live generate the lip line. That usually works best for small mouths. If it does not, split the upper and lower outlines into `mouth upper lip line` and `mouth lower lip line`, and keep only the colors inside the mouth in `mouth`. On very small mouths, lines you split yourself easily end up crooked.

**The original has a closed mouth. How do I split it?**
Ask the AI to draw a naturally open mouth in the same place. The mouth will then show up red in the comparison, which you can ignore. The PSD is still created even if you see "Too different from the reference".

**Animal ears turn semi-transparent when the head turns?**
Layers named `ears` are treated as human ears, which fade out when the head turns. Rename them to `headwear ear left` and `headwear ear right`.

**The ends of a headband lift up, or the base of antlers floats, when the head turns?**
Rename the layer so that it moves with the back hair. On Hazel, the headband is `back hair band` and the antlers are `back hair antlers`. Then check the order in `layers.json`. `init` puts them next to the back hair, so you need to move them forward yourself.

**Gray patches at the corners of the eyes?**
Turn off the setting that shows the eyes through the bangs. See [step 6 of the tutorial](tutorial.en.md#6-generate-the-model). The `p2l export` command does not have this option, so use the desktop app to export `.p2lrt`.

**An extra line like a headband appears on top of the head when it tilts down or turns?**
The bangs and the back hair both have an outline at the same place on top of the head. When they move apart, the outline of the bangs shows. In a drawing program, erase the outermost black line at the top of `parts/front hair.png` (and of the side hair if it reaches the top), leave the outline to `back hair`, and run `build` again. Erasing about 10 pixels removed the line for us, but a short stretch of outline at the side of the head becomes fainter when it turns. If the line is not obvious, leave it.

**The eyelashes break into pieces when the eyes close?**
We have seen two causes:

- **Invisible specks in the image (the bigger cause)**: transparent images from AI often have scattered dots that are almost fully transparent, and they stretch the layer to the size of the whole canvas. The current `key` command removes them. If you made your parts with an older version, delete the eye layers in `parts/` (files starting with `eyelash`, `eyewhite` or `irides`), run `key` and `build` again, and generate the model again. Back up any files you edited yourself first
- **The `eyelash` layer also contains the eyelid crease or the lower eyeliner**: move the crease to `face` and the lower eyeliner to `eyewhite line-r` and `eyewhite line-l`, so that `eyelash` has only the upper lashes

**The lower eyelid line stays visible when the eyes close?**
Do not draw it in `face` or `eyelash`. Put it in its own layer with a name starting with `eyewhite`, and it will fold away when the eyes close. Hazel uses `eyewhite line-r`. She only has this line on one side, so the check notes that `eyewhite line-l` was not found. You can ignore that.

**PSD2Live says layer names are duplicated?**
This appears for left and right pairs. PSD2Live tells them apart by itself, so you can ignore it.

**Can I use someone else's character?**
You need their permission first. Many commissions and character licenses do not cover turning the art into Live2D, and some forbid giving it to AI.

**Can `kit.py` handle shadow layers?**
For now, every layer is treated as a normal layer. If you need blend modes such as Multiply, set them in the PSD or in PSD2Live.
