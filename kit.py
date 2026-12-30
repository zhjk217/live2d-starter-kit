"""把拆好的透明 PNG 檢查、疊成分層 PSD，再和原圖比對。

    python kit.py key   <角色資料夾>   把 raw/ 裡的圖縮放成原圖大小，存進 parts/（透明背景保留，洋紅底去掉）
    python kit.py init  <角色資料夾>   依檔名猜前後順序，產生 layers.json
    python kit.py check <角色資料夾>   只檢查 PNG，不產生檔案
    python kit.py build <角色資料夾>   檢查 → 產生 out/character.psd → 和原圖比對

修圖用，會改 parts/ 裡的圖，改之前先備份到 backup/：

    python kit.py align      <角色資料夾>   把位置跑掉的部件移回原圖的位置
    python kit.py straighten <角色資料夾>   頭歪的時候，把原圖和所有部件一起轉正
    python kit.py backhair   <角色資料夾>   產生只剩後髮的圖，拿去請 AI 補完整
    python kit.py eyes       <角色資料夾>   用原圖看得見的部分重做眼珠，被遮住的用旁邊的顏色補

角色資料夾裡要有 reference.png（原圖）和 parts/（透明 PNG，檔名就是圖層名）。
訊息會依系統語言顯示中文或英文，也可以用 --lang zh 或 --lang en 指定。
"""
import argparse
import json
import locale
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer

import retouch

HELP_EN = """Check transparent part PNGs, stack them into a layered PSD and compare it with the reference.

    python kit.py key   <folder>   scale the images in raw/ to the reference size and save them to parts/
                                   (keeps transparency, removes magenta backgrounds)
    python kit.py init  <folder>   guess the layer order from the file names and create layers.json
    python kit.py check <folder>   only check the PNGs, create nothing
    python kit.py build <folder>   check, create out/character.psd and compare it with the reference

Fixing parts. These change the images in parts/ and back up the old ones to backup/ first:

    python kit.py align      <folder>   move misplaced parts back to where they are in the reference
    python kit.py straighten <folder>   rotate the reference and all parts when the head is tilted
    python kit.py backhair   <folder>   create an image with only the visible back hair, for the AI to complete
    python kit.py eyes       <folder>   rebuild the irises from the visible parts of the reference

The folder needs reference.png (the original image) and parts/ (transparent PNGs named after their layers).
Messages follow the system language. Use --lang zh or --lang en to choose.
"""
LANG = "zh" if (locale.getlocale()[0] or "").lower().startswith(("zh", "chinese")) else "en"


def msg(zh, en):
    return zh if LANG == "zh" else en


# 由後到前。init 用它猜順序；猜錯就直接改 layers.json。
ORDER = [
    "back hair", "wings", "tail", "neck", "legwear", "footwear", "bottomwear", "topwear",
    "neckwear", "handwear", "ears", "earwear", "face", "facedetail", "nose", "mouth",
    "tooth", "tongue", "eyewhite", "irides", "eyewhite line", "eyelash", "eye close", "eyebrow",
    "front hair side", "front hair", "eyewear", "headwear", "objects",
]
DIFF_LEVEL = 24     # 單一色版差超過這個值，才算「看得出不同」
DIFF_LIMIT = 8.0    # 不同的像素超過角色面積的百分之幾，就算沒過；AI 重畫的線條通常會差 5% 左右


def rank(name):
    """回傳 ORDER 裡的位置；認不得回傳 None。長的名稱先比，避免 ears 搶走 earwear。"""
    low = name.lower()
    for key in sorted(ORDER, key=len, reverse=True):
        if low.startswith(key):
            return ORDER.index(key)
    return None


def open_png(path):
    try:
        with Image.open(path) as im:
            im.load()
    except Image.DecompressionBombError as e:
        raise OSError(str(e)) from e
    if im.mode.startswith("I;16"):      # 16 位元灰階直接轉 RGBA 會整張變白
        im = Image.fromarray((np.asarray(im) >> 8).astype(np.uint8))
    return im


def open_reference(folder):
    try:
        return open_png(folder / "reference.png").convert("RGBA")
    except OSError:
        sys.exit(msg(f"{folder / 'reference.png'} 打不開，檔案可能壞了、太大，或不是圖片",
            f"Cannot open {folder / 'reference.png'}. It may be damaged, too large, or not an image"))


def load(folder):
    path = folder / "layers.json"
    if not path.is_file():
        sys.exit(msg(f'找不到 {path}，請先執行：python kit.py init "{folder}"',
            f'{path} not found. Run this first: python kit.py init "{folder}"'))
    try:
        names = json.loads(path.read_text(encoding="utf-8-sig"))["layers_back_to_front"]
    except (ValueError, KeyError, TypeError) as e:
        sys.exit(msg(f"{path} 格式不對，常見原因是多或少了逗號、引號（{e}）",
            f"{path} is not valid. Usually a comma or quote is missing or extra ({e})"))
    if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
        sys.exit(msg(f"{path} 格式不對：layers_back_to_front 要是圖層名的清單，而且不能是空的",
            f"{path} is not valid: layers_back_to_front must be a list of layer names and cannot be empty"))
    return names, open_reference(folder)


def key_magenta(im, size):
    """去掉洋紅底：洋紅＝紅和藍都高、綠低。邊緣依混到多少洋紅算成半透明，並把混到的洋紅扣掉。"""
    rgb = np.asarray(im.convert("RGB").resize(size, Image.LANCZOS)).astype(float)
    magenta = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]
    edge, edge_magenta = (np.concatenate([x[0], x[-1], x[:, 0], x[:, -1]]) for x in (rgb, magenta))
    # 部件可能碰到圖邊，所以只要四分之一的圖邊是洋紅就算數
    if (edge_magenta > 180).mean() < 0.25:
        return None
    bg = np.median(edge[edge_magenta > 180], axis=0)
    strength = min(bg[0], bg[2]) - bg[1]
    alpha = np.clip(1 - (magenta - 25) / (strength * 0.9 - 25), 0, 1)
    alpha[alpha < 0.03] = 0
    a = alpha[..., None]
    color = np.where(a > 0, (rgb - (1 - a) * bg) / np.maximum(a, 0.02), 0).clip(0, 255)
    return Image.fromarray(np.dstack([color, alpha * 255]).round().astype(np.uint8))


def see_through_inside(im):
    """部件內部（不含邊緣）變成半透明的比例。紫色、粉色的部件會被當成混到洋紅底。"""
    alpha = im.getchannel("A")
    inside = np.asarray(alpha.filter(ImageFilter.MinFilter(15))) > 0
    return (inside & (np.asarray(alpha) < 235)).sum() / max(inside.sum(), 1)


def split_pair(im):
    """左右成對的部件畫在同一張：從最寬的空白切開，回傳 (畫面左, 畫面右)。

    切不開，或兩半大小差 3 倍以上（多半是雜點或只畫了一邊），回傳 None。"""
    cols = np.nonzero((np.asarray(im)[..., 3] > 25).any(axis=0))[0]
    if len(cols) < 2 or np.diff(cols).max() < 2:
        return None
    gap = np.diff(cols).argmax()
    cut = int(cols[gap] + cols[gap + 1]) // 2
    halves = []
    for box in ((0, 0, cut, im.height), (cut, 0, im.width, im.height)):
        half = Image.new("RGBA", im.size)
        half.paste(im.crop(box), box[:2])
        halves.append(half)
    small, big = sorted((np.asarray(h)[..., 3] > 25).sum() for h in halves)
    return halves if small * 3 > big else None


def cmd_key(folder):
    size = open_reference(folder).size
    files = sorted(p for p in (folder / "raw").glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    if not files:
        sys.exit(msg(f"{folder / 'raw'} 裡沒有圖片（可以用 JPG、PNG、WebP）",
            f"No images in {folder / 'raw'} (JPG, PNG and WebP work)"))
    (folder / "parts").mkdir(exist_ok=True)
    failed = 0
    for path in files:
        pair = path.stem.lower().endswith("-lr")
        names = [path.stem[:-3] + "-r", path.stem[:-3] + "-l"] if pair else [path.stem]
        targets = [folder / "parts" / f"{n}.png" for n in names]
        exists = [t.name for t in targets if t.exists()]
        if exists:
            print(msg(f"[略過] {', '.join(exists)} 已經存在，要重做請先刪掉",
                f"[skipped] {', '.join(exists)} already exists. Delete it first to redo it"))
            continue
        try:
            im = open_png(path)
        except OSError:
            print(msg(f"[錯誤] {path.name} 打不開，檔案可能壞了，或不是圖片",
                f"[error] Cannot open {path.name}. It may be damaged or not an image"))
            failed += 1
            continue
        if abs(im.width / im.height - size[0] / size[1]) > 0.01:
            print(msg(f"[注意] {path.name} 的長寬比和原圖不同，縮放後會變形",
                f"[note] {path.name} has different proportions from the reference, so scaling will distort it"))
        rgba = im.convert("RGBA")
        if rgba.getchannel("A").getbbox() is None:
            print(msg(f"[錯誤] {path.name} 是空的", f"[error] {path.name} is empty"))
            failed += 1
            continue
        # 有 5% 以上完全透明，就當成透明背景的圖，不用去背
        transparent = (np.asarray(rgba)[..., 3] == 0).mean() >= 0.05
        keyed = rgba.resize(size, Image.LANCZOS) if transparent else key_magenta(im, size)
        if keyed is None:
            print(msg(f"[錯誤] {path.name} 的背景不是透明，也不是洋紅色 #FF00FF",
                f"[error] The background of {path.name} is neither transparent nor magenta #FF00FF"))
            failed += 1
            continue
        keyed = retouch.drop_specks(keyed)
        if keyed.getchannel("A").getbbox() is None:
            print(msg(f"[錯誤] {path.name} 只有幾乎看不見的淡點，沒有部件",
                f"[error] {path.name} only has dots that are almost invisible, and no part"))
            failed += 1
            continue
        images = split_pair(keyed) if pair else [keyed]
        if images is None:
            print(msg(f"[錯誤] {path.name} 切不開：左右兩個部件連在一起、大小差太多，或圖上有雜點",
                f"[error] Cannot split {path.name}: the left and right parts touch, differ too much in size, or there are stray specks"))
            failed += 1
            continue
        if not transparent and see_through_inside(keyed) > 0.08:
            print(msg(f"[注意] {path.name} 有一塊變成半透明，可能是紫色或粉色被當成背景，請打開 parts/ 確認",
                f"[note] Part of {path.name} became semi-transparent. Purple or pink may have been treated as background. Check it in parts/"))
        for image, target in zip(images, targets):
            image.save(target)
            print(msg(f"已產生 {target}", f"Created {target}"))
    if failed:
        sys.exit(msg(f"有 {failed} 張沒有完成", f"{failed} image(s) could not be processed"))


def cmd_init(folder):
    path = folder / "layers.json"
    if path.exists():
        sys.exit(msg(f"{path} 已經存在，不覆蓋。要重來請先自己刪掉它。",
            f"{path} already exists and will not be overwritten. Delete it yourself to start over."))
    names = [p.stem for p in (folder / "parts").glob("*.png")]
    if not names:
        sys.exit(msg(f"{folder / 'parts'} 裡沒有 PNG", f"No PNG files in {folder / 'parts'}"))
    unknown = sorted(n for n in names if rank(n) is None)
    names.sort(key=lambda n: (len(ORDER) if rank(n) is None else rank(n), n))
    path.write_text(json.dumps({"layers_back_to_front": names}, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print(msg(f"已產生 {path}，共 {len(names)} 層。請打開確認由後到前的順序。",
        f"Created {path} with {len(names)} layers. Open it and check the back-to-front order."))
    for n in unknown:
        print(msg(f"  認不得「{n}」，先放在最上層（清單最後面）", f'  Unknown name "{n}", placed on top (end of the list)'))


def check(folder, names, ref):
    """回傳 (errors, warnings, images)。"""
    errors, warnings, images, centers = [], [], {}, {}
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        errors.append(msg(f"layers.json 有重複的圖層：{', '.join(sorted(dup))}",
            f"layers.json lists these layers more than once: {', '.join(sorted(dup))}"))
    found = {p.stem for p in (folder / "parts").glob("*.png")}
    for extra in sorted(found - set(names)):
        warnings.append(msg(f"{extra}.png 沒有寫進 layers.json，不會放進 PSD。自己加進去，或刪掉 layers.json 重跑 init",
            f"{extra}.png is not in layers.json, so it will not be in the PSD. Add it, or delete layers.json and run init again"))
    for n in names:
        path = folder / "parts" / f"{n}.png"
        if not n.isascii():
            errors.append(msg(f"「{n}」：圖層名只能用英文", f'"{n}": layer names must be in English'))
            continue
        if n.lower().endswith("-lr"):
            errors.append(msg(f"{n} 要分成 {n[:-3]}-l 和 {n[:-3]}-r 兩個檔案。放進 raw/ 再跑 key，會自動切開",
                f"{n} must be split into {n[:-3]}-l and {n[:-3]}-r. Put it in raw/ and run key to split it automatically"))
            continue
        if n not in found:
            errors.append(msg(f"缺少 {path.name}（大小寫也要相同）",
                f"{path.name} is missing (upper and lower case must match too)"))
            continue
        try:
            im = open_png(path)
        except OSError:
            errors.append(msg(f"{path.name} 打不開，檔案可能壞了，或不是圖片",
                f"Cannot open {path.name}. It may be damaged or not an image"))
            continue
        if "A" not in im.getbands() and "transparency" not in im.info:
            errors.append(msg(f"{path.name} 沒有透明背景", f"{path.name} has no transparent background"))
            continue
        im = im.convert("RGBA")
        if im.size != ref.size:
            errors.append(msg(f"{path.name} 是 {im.size}，和原圖 {ref.size} 不同",
                f"{path.name} is {im.size}, but the reference is {ref.size}"))
            continue
        alpha = np.asarray(im)[..., 3]
        if not alpha.any():
            errors.append(msg(f"{path.name} 是空的", f"{path.name} is empty"))
            continue
        if (alpha > 0).mean() > 0.95:
            errors.append(msg(f"{path.name} 幾乎整張都有顏色，背景沒去乾淨",
                f"{path.name} is filled almost everywhere, so its background was not removed"))
            continue
        if rank(n) is None:
            warnings.append(msg(f"「{n}」不是建議的圖層名，PSD2Live 可能認不出部位",
                f'"{n}" is not a recommended layer name. PSD2Live may not recognize the part'))
        images[n] = im
        centers[n] = np.nonzero(alpha)[1].mean()
    for n in names:
        if n.endswith("-l"):
            other = n[:-2] + "-r"
            if other not in names:
                warnings.append(msg(f"有 {n}，但沒有 {other}", f"Found {n} but not {other}"))
            elif n in centers and other in centers and centers[n] <= centers[other]:
                errors.append(msg(f"{n} 和 {other} 左右相反：-l 是角色的左邊，也就是畫面右邊",
                    f"{n} and {other} are swapped: -l is the character's left, which is the right side of the image"))
        elif n.endswith("-r") and n[:-2] + "-l" not in names:
            warnings.append(msg(f"有 {n}，但沒有 {n[:-2]}-l", f"Found {n} but not {n[:-2]}-l"))
    return errors, warnings, images


def report(errors, warnings):
    for w in warnings:
        print(msg(f"[注意] {w}", f"[note] {w}"))
    for e in errors:
        print(msg(f"[錯誤] {e}", f"[error] {e}"))
    if errors:
        sys.exit(msg(f"有 {len(errors)} 個錯誤，先修好再繼續", f"{len(errors)} error(s). Fix them before continuing"))


def write_psd(names, images, size, path):
    psd = PSDImage.new("RGBA", size)
    for n in names:
        box = images[n].getbbox()
        psd.append(PixelLayer.frompil(images[n].crop(box), psd, n, top=box[1], left=box[0]))
    psd.save(path)


def flatten_psd(path):
    """重新讀回 PSD 再疊圖，比的是真正存進檔案的內容。"""
    psd = PSDImage.open(path)
    flat = Image.new("RGBA", psd.size)
    for layer in psd:
        full = Image.new("RGBA", psd.size)
        full.paste(layer.topil().convert("RGBA"), (layer.left, layer.top))
        flat.alpha_composite(full)
    return [layer.name for layer in psd], flat


def on_white(im):
    base = Image.new("RGBA", im.size, "white")
    base.alpha_composite(im)
    return np.asarray(base.convert("RGB")).astype(int)


def compare(flat, ref, path):
    """存「原圖｜疊回去｜不同處標紅」，回傳不同的像素佔角色面積的百分比。"""
    a, b = on_white(ref), on_white(flat)
    diff = np.abs(a - b).max(axis=2) > DIFF_LEVEL
    area = ((a < 250).any(axis=2) | (b < 250).any(axis=2)).sum()
    mark = (b * 0.35 + 255 * 0.65).astype(int)
    mark[diff] = (230, 0, 0)
    Image.fromarray(np.concatenate([a, b, mark], axis=1).astype(np.uint8)).save(path)
    return 100 * diff.sum() / max(area, 1)


def cmd_check(folder):
    names, ref = load(folder)
    errors, warnings, _ = check(folder, names, ref)
    report(errors, warnings)
    print(msg(f"檢查通過，共 {len(names)} 層", f"Check passed, {len(names)} layers"))


def cmd_build(folder):
    names, ref = load(folder)
    errors, warnings, images = check(folder, names, ref)
    report(errors, warnings)
    out = folder / "out"
    out.mkdir(exist_ok=True)
    try:
        write_psd(names, images, ref.size, out / "character.psd")
        saved, flat = flatten_psd(out / "character.psd")
        if saved != names:
            sys.exit(msg(f"PSD 讀回來的圖層不對：{saved}", f"The PSD has the wrong layers when read back: {saved}"))
        percent = compare(flat, ref, out / "compare.png")
    except PermissionError as e:
        sys.exit(msg(f"{e.filename} 不能寫入，請先關閉正在開著它的程式",
            f"Cannot write {e.filename}. Close the program that has it open"))
    print(msg(f"已產生 {out / 'character.psd'}，共 {len(names)} 層",
        f"Created {out / 'character.psd'} with {len(names)} layers"))
    print(msg(f"和原圖不同的地方：{percent:.2f}%（上限 {DIFF_LIMIT}%），對照圖：{out / 'compare.png'}",
        f"Different from the reference: {percent:.2f}% (limit {DIFF_LIMIT}%). Comparison: {out / 'compare.png'}"))
    if percent > DIFF_LIMIT:
        sys.exit(msg("和原圖差太多，請看對照圖的紅色區域",
            "Too different from the reference. Look at the red areas in the comparison image"))


def read_parts(folder, size):
    images = {}
    for path in sorted((folder / "parts").glob("*.png")):
        try:
            im = open_png(path).convert("RGBA")
        except OSError:
            sys.exit(msg(f"{path} 打不開，檔案可能壞了，或不是圖片", f"Cannot open {path}. It may be damaged or not an image"))
        if im.size != size:
            sys.exit(msg(f"{path.name} 是 {im.size}，和原圖 {size} 不同。先放進 raw/ 跑 key，或自己縮放",
                f"{path.name} is {im.size}, but the reference is {size}. Put it in raw/ and run key, or resize it yourself"))
        images[path.stem] = im
    return images


def save_parts(folder, command, changed, ref=None):
    """先把要改的檔案備份起來，再存新的。"""
    number = 1
    while (backup := folder / "backup" / f"{number:02d}-{command}").exists():
        number += 1
    files = {folder / "parts" / f"{n}.png": im for n, im in changed.items()}
    if ref is not None:
        files[folder / "reference.png"] = ref
    for path in files:
        target = backup / path.relative_to(folder)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    for path, im in files.items():
        try:
            im.save(path)
        except OSError as e:
            sys.exit(msg(f"{path} 不能寫入（{e.strerror}），只改到一半。請把 {backup} 裡的檔案全部複製回來，關閉開著圖片的程式再重跑",
                f"Cannot write {path} ({e.strerror}), so only some files were changed. Copy everything in {backup} back, close any program that has the images open, and run this again"))
    print(msg(f"改之前的檔案在 {backup}，不滿意就複製回來",
        f"The previous files are in {backup}. Copy them back if you do not like the result"))


def cmd_align(folder, args):
    ref = open_reference(folder)
    images = read_parts(folder, ref.size)
    if not images:
        sys.exit(msg(f"{folder / 'parts'} 裡沒有 PNG", f"No PNG files in {folder / 'parts'}"))
    ref_rgb, reach, changed, unsure = retouch.rgb_on_white(ref), max(round(ref.width * 0.03), 8), {}, []
    for name, im in images.items():
        found = retouch.find_shift(im, ref_rgb, reach)
        if found is None:
            unsure.append(name)
            continue
        dx, dy, now, best, rival = found
        # 要夠像，而且明顯只有這個位置像，才能相信
        if best < 0.2 or rival > best * 0.75:
            unsure.append(name)
        elif best - now < 0.1 or (dx, dy) == (0, 0):
            print(msg(f"{name}：位置沒問題", f"{name}: position is fine"))
        elif max(abs(dx), abs(dy)) >= reach:
            print(msg(f"[注意] {name} 偏移超過 {reach} 像素，沒有移動，請自己對齊或重拆",
                f"[note] {name} is off by more than {reach} px, so it was not moved. Align it yourself or redraw it"))
        else:
            changed[name] = retouch.move(im, dx, dy)
            steps = [msg(f"往{way[v > 0]} {abs(v)} 像素",
                f"{abs(v)} px {way[v > 0]}") for v, way in ((dx, msg("左右",
                ("left", "right"))), (dy, msg("上下", ("up", "down")))) if v]
            print(msg(f"{name}：{'、'.join(steps)}", f"{name}: moved {', '.join(steps)}"))
    if unsure:
        print(msg(f"[注意] 看不出對不對，沒有移動，請自己看：{', '.join(unsure)}",
            f"[note] Could not tell whether these are in the right place, so they were not moved. Check them yourself: {', '.join(unsure)}"))
    if changed:
        save_parts(folder, "align", changed)
    print(msg(f"移動了 {len(changed)} 個部件", f"Moved {len(changed)} part(s)"))


def cmd_straighten(folder, args):
    ref = open_reference(folder)
    images = read_parts(folder, ref.size)
    angle = args.angle if args.angle is not None else retouch.eye_tilt(images)
    if angle is None:
        sys.exit(msg("沒有左右成對的眼睛圖層，量不出歪了幾度。請用 --angle 指定，畫面右邊的眼睛比較低就填正數",
            "No matching left and right eye layers, so the tilt cannot be measured. Use --angle, positive if the eye on the right side of the image is lower"))
    if abs(angle) < 0.5:
        print(msg(f"頭只歪 {abs(angle):.1f} 度，不用轉",
            f"The head is only tilted {abs(angle):.1f} degrees. No need to rotate"))
        return
    if abs(angle) > 15:
        sys.exit(msg(f"歪了 {abs(angle):.1f} 度，太多了，轉完脖子會變形。請換一張頭比較正的圖",
            f"The head is tilted {abs(angle):.1f} degrees. That is too much, and rotating would distort the neck. Use an image with a straighter head"))
    face = images["face"].getbbox() if "face" in images else None
    if args.chin is None and face is None:
        sys.exit(msg("沒有 face 圖層，不知道下巴在哪裡。請用 --chin 指定下巴離圖片上緣幾個像素",
            "No face layer, so the chin position is unknown. Use --chin to give the distance from the top of the image to the chin in pixels"))
    chin = args.chin if args.chin is not None else face[3]
    middle = (face[0] + face[2]) / 2 if face else ref.width / 2
    fade = (face[3] - face[1]) * 0.85 if face else ref.height * 0.2
    turned = {n: retouch.straighten(im, angle, (middle, chin), fade) for n, im in images.items()}
    new_ref = retouch.straighten(ref, angle, (middle, chin), fade)
    if ref.getchannel("A").getextrema()[0] == 255:
        new_ref = Image.alpha_composite(Image.new("RGBA", ref.size, "white"), new_ref)
    for name, im in turned.items():
        a, b = images[name].getbbox(), im.getbbox()
        if a and b and ((b[0] == 0 < a[0]) or (b[1] == 0 < a[1]) or (b[2] == ref.width > a[2])):
            print(msg(f"[注意] {name} 轉完碰到圖的邊緣，可能被切掉。先把原圖四周加寬再做",
                f"[note] {name} touches the edge of the image after rotating and may be cut off. Add space around the reference and try again"))
    save_parts(folder, "straighten", turned, new_ref)
    left = retouch.eye_tilt(turned)
    print(msg(f"轉了 {abs(angle):.1f} 度",
        f"Rotated {abs(angle):.1f} degrees") + (msg(f"，現在還歪 {abs(left):.1f} 度",
        f", still tilted {abs(left):.1f} degrees") if left is not None else ""))
    print(msg("之後再請 AI 拆圖，要改用新的 reference.png（用雲端硬碟的話要重新上傳、換連結）。raw/ 裡的舊圖還是歪的，不要再跑 key",
        "From now on, give the AI the new reference.png (on Google Drive, upload it again and use the new link). The old images in raw/ are still tilted, so do not run key on them again"))


def cmd_backhair(folder, args):
    target = folder / "back_hair_visible.png"
    if target.exists():
        sys.exit(msg(f"{target} 已經存在，不覆蓋。要重做請先刪掉或改名",
            f"{target} already exists and will not be overwritten. Delete or rename it first to redo it"))
    ref = open_reference(folder)
    images = read_parts(folder, ref.size)
    others = [im for n, im in images.items() if n != "back hair"]
    if not others:
        sys.exit(msg("先把後髮以外的部件都拆好，再執行這一步", "Split every part except the back hair first, then run this again"))
    im, keep = retouch.visible_back_hair(ref, others)
    if keep.mean() < 0.001:
        sys.exit(msg("找不到看得見的後髮，可能整個被遮住了", "No visible back hair found. It may be completely covered"))
    im.save(target)
    print(msg(f"已產生 {target}", f"Created {target}"))
    print(msg("請打開看一下。還有不是後髮的東西，通常是有部件沒拆到，用洋紅色 #FF00FF 塗掉再給 AI",
        "Open it and check. If anything other than back hair remains, a part is usually missing. Paint it over with magenta #FF00FF before giving the image to the AI"))


def cmd_eyes(folder, args):
    names, ref = load(folder)
    images = read_parts(folder, ref.size)
    ref_rgb, changed = retouch.rgb_on_white(ref), {}
    for side, where in (("-r", msg("畫面左邊", "left side of the image")), ("-l", msg("畫面右邊", "right side of the image"))):
        iris, white = f"irides{side}", f"eyewhite{side}"
        if iris not in names or not {iris, white} <= images.keys():
            print(msg(f"[注意] {where}的眼睛沒有 {iris} 和 {white}，略過",
                f"[note] Skipped the eye on the {where}: {iris} and {white} are both needed"))
            continue
        above = [images[n] for n in names[names.index(iris) + 1:]
                 if n in images and not n.startswith(("eyewhite", "irides"))]
        before = retouch.iris_miss(images[iris], images[white], above, ref_rgb)
        if before is not None and before < 0.3:
            print(msg(f"{where}的眼珠和原圖對得上，沒有修改", f"Iris on the {where}: matches the reference, not changed"))
            continue
        done = before and retouch.repair_iris(images[iris], images[white], above, ref_rgb)
        if not done:
            print(msg(f"[注意] {where}的眼珠被遮住太多，或和眼白顏色太接近，沒有修改",
                f"[note] Iris on the {where}: too covered, or too close to the eye white color. Not changed"))
            continue
        after = retouch.iris_miss(done, images[white], above, ref_rgb)
        if after > before * 0.7:
            print(msg(f"[注意] {where}的眼珠和原圖對不上，自動修也沒有比較好，沒有修改。請重新產生",
                f"[note] Iris on the {where}: does not match the reference, and the automatic fix was not better. Not changed. Generate it again"))
            continue
        changed[iris] = done
        print(msg(f"{where}的眼珠修好了，和原圖不同的地方從 {before:.0%} 降到 {after:.0%}",
            f"Iris on the {where}: fixed. Difference from the reference went from {before:.0%} to {after:.0%}"))
    if changed:
        save_parts(folder, "eyes", changed)
        print(msg("請放大看眼睛。眼珠被遮住的地方是用旁邊的顏色補的，不一定對",
            "Zoom in and check the eyes. Covered areas were filled with nearby colors and may not be right"))


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    global LANG
    lang = argparse.ArgumentParser(add_help=False)
    lang.add_argument("--lang", choices=["zh", "en"], default=LANG)
    LANG = lang.parse_known_args()[0].lang      # 先決定語言，說明文字才能跟著換
    ap = argparse.ArgumentParser(parents=[lang], description=msg(__doc__, HELP_EN), formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["key", "init", "check", "build", "align", "straighten", "backhair", "eyes"])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--angle", type=float, help=msg("straighten 用：頭歪了幾度，畫面右邊的眼睛比較低就填正數",
        "for straighten: how many degrees the head is tilted, positive if the eye on the right side of the image is lower"))
    ap.add_argument("--chin", type=int, help=msg("straighten 用：下巴離圖片上緣幾個像素",
        "for straighten: distance from the top of the image to the chin, in pixels"))
    args = ap.parse_args()
    if not (args.folder / "reference.png").is_file():
        sys.exit(msg(f"找不到 {args.folder / 'reference.png'}（原圖要存成 PNG）",
            f"{args.folder / 'reference.png'} not found (save the original image as PNG)"))
    retouching = {"align": cmd_align, "straighten": cmd_straighten, "backhair": cmd_backhair, "eyes": cmd_eyes}
    if args.command in retouching:
        retouching[args.command](args.folder, args)
    else:
        {"key": cmd_key, "init": cmd_init, "check": cmd_check, "build": cmd_build}[args.command](args.folder)


if __name__ == "__main__":
    main()
