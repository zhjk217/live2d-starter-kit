"""修圖用的運算：對齊、轉正、只留看得見的後髮、用原圖修眼珠。由 kit.py 呼叫。"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MATCH = 24          # 單一色版差在這個值以內，算顏色相同
COVER = 10          # 透明度超過這個值，就算蓋住下面的圖層


def rgb_on_white(im):
    base = Image.new("RGBA", im.size, "white")
    base.alpha_composite(im)
    return np.asarray(base.convert("RGB")).astype(np.int16)


def alpha_of(im):
    return np.asarray(im.getchannel("A"))


def solid_box(im):
    """部件的範圍。AI 的圖常有幾乎看不見的散點，不能算進去。"""
    return im.getchannel("A").point(lambda a: 255 * (a > 127)).getbbox()


def spread(mask, px):
    """把 mask 往外擴 px 個像素；px 是負數就往內縮。"""
    im = Image.fromarray(mask.astype(np.uint8) * 255)
    size = 2 * abs(px) + 1
    return np.asarray(im.filter(ImageFilter.MaxFilter(size) if px > 0 else ImageFilter.MinFilter(size))) > 0


def drop_specks(im):
    """清掉 AI 透明圖上幾乎看不見的散點。散點會把圖層範圍撐到整張圖，眼睛的圖層閉眼時就會碎掉。

    只清離實心部分遠，而且淡到看不見，或又淡又零星的點；腮紅、淡淡的細線會留著。"""
    a = np.asarray(im).copy()
    alpha = a[..., 3]
    near = Image.fromarray((alpha > 0).astype(np.uint8) * 255).filter(ImageFilter.BoxBlur(4))
    patch = np.asarray(near) >= 38          # 周圍 9x9 裡有 12 點以上，就不是零星的點
    a[~spread(alpha > 127, 4) & ((alpha < 8) | (alpha < 64) & ~patch)] = 0
    return Image.fromarray(a)


def soft(mask, radius):
    im = Image.fromarray(mask.astype(np.uint8) * 255)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius))).astype(float) / 255


# ---- 對齊 ----

def find_shift(part, ref_rgb, reach):
    """找出部件要移動多少才最像原圖，回傳 (dx, dy, 原本相同的比例, 移動後相同的比例, 別處最高的比例)。
    「別處最高」和「移動後」差不多，表示放哪裡都像，這個結果不能信。

    只比有線條、有明暗變化的地方。整片同色的地方移到哪裡都很像，不能拿來判斷。"""
    a = np.asarray(part).astype(np.int16)
    solid = a[..., 3] > 240
    grey = a[..., :3].mean(axis=2)
    edge = np.zeros(grey.shape, bool)
    edge[1:-1, 1:-1] = (np.abs(grey[1:-1, 2:] - grey[1:-1, :-2]) + np.abs(grey[2:, 1:-1] - grey[:-2, 1:-1])) > 40
    ys, xs = np.nonzero(solid & edge)
    if len(ys) < 60:            # 眉毛、睫毛這種細小的部件，整個拿來比
        ys, xs = np.nonzero(solid)
    if len(ys) < 60:
        return None
    pick = np.random.default_rng(0).permutation(len(ys))
    h, w = grey.shape

    def score(dx, dy, count):
        y, x = ys[pick[:count]], xs[pick[:count]]
        ty, tx = y + dy, x + dx
        ok = (ty >= 0) & (ty < h) & (tx >= 0) & (tx < w)
        same = np.abs(ref_rgb[ty[ok], tx[ok]] - a[y[ok], x[ok], :3]).max(axis=1) < MATCH
        return same.sum() / len(y)

    grid = [(dx, dy) for dx in range(-reach, reach + 1, 2) for dy in range(-reach, reach + 1, 2)]
    top = sorted(grid, key=lambda s: score(*s, 3000), reverse=True)[:12]
    near = {(x + i, y + j) for x, y in top for i in (-1, 0, 1) for j in (-1, 0, 1)}
    best = max(near, key=lambda s: (score(*s, 20000), -abs(s[0]) - abs(s[1])))
    far = [s for s in grid if max(abs(s[0] - best[0]), abs(s[1] - best[1])) >= 10]
    rival = max(score(*s, 3000) for s in far)
    return (*best, score(0, 0, 20000), score(*best, 20000), rival)


def move(im, dx, dy):
    out = Image.new("RGBA", im.size)
    out.paste(im, (dx, dy))
    return out


# ---- 轉正 ----

def eye_tilt(images):
    """用左右成對的眼睛圖層量頭歪了幾度；正數是畫面右邊比較低。量不到回傳 None。"""
    found = []
    for name in ("eyewhite", "eyelash", "irides"):
        pair = [images.get(f"{name}{side}") for side in ("-r", "-l")]
        if None in pair or not all((alpha_of(im) > 25).any() for im in pair):
            continue
        (x0, y0), (x1, y1) = (tuple(v.mean() for v in np.nonzero(alpha_of(im) > 25)[::-1]) for im in pair)
        found.append(np.degrees(np.arctan2(y1 - y0, x1 - x0)))
    return float(np.median(found)) if found else None


def straighten(im, angle, pivot, fade):
    """下巴以上轉 angle 度（正數是逆時針），往下 fade 個像素內逐漸減少到不動。"""
    w, h = im.size
    step = 24
    box = im.getbbox()
    if box is None:
        return im
    # 只算部件可能轉到的範圍，其他地方本來就是空的
    room = abs(np.radians(angle)) * max(np.hypot(x - pivot[0], y - pivot[1]) for x in box[::2] for y in box[1::2]) + step

    def source(x, y):
        t = np.clip((pivot[1] + fade * 0.8 - y) / fade, 0, 1)
        t = t * t * (3 - 2 * t)
        r = np.radians(angle)
        dx, dy = x - pivot[0], y - pivot[1]
        sx, sy = pivot[0] + np.cos(r) * dx - np.sin(r) * dy, pivot[1] + np.sin(r) * dx + np.cos(r) * dy
        return float(x + t * (sx - x)), float(y + t * (sy - y))

    mesh = []
    for y in range(0, h, step):
        for x in range(0, w, step):
            x1, y1 = min(x + step, w), min(y + step, h)
            if x1 < box[0] - room or x > box[2] + room or y1 < box[1] - room or y > box[3] + room:
                continue
            mesh.append(((x, y, x1, y1), (*source(x, y), *source(x, y1), *source(x1, y1), *source(x1, y))))
    return im.transform(im.size, Image.Transform.MESH, mesh, Image.Resampling.BICUBIC)


# ---- 後髮 ----

def blank(ref):
    """透明或和白底同色的地方。看起來是白底，實際常常是 242 左右的淺灰，還有深淺，所以從圖邊量。"""
    rgb = rgb_on_white(ref)
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    light = border.min(axis=1)
    light = light[light >= 235]
    paper = min(np.percentile(light, 2) - 2, 244) if len(light) else 244
    plain = rgb.max(axis=2) - rgb.min(axis=2) <= 6
    return (alpha_of(ref) < 10) | ((rgb.min(axis=2) >= paper) & plain)


def outside(empty):
    """和圖邊相連的背景。縮小後再填色，速度才夠快。"""
    im = Image.fromarray(empty.astype(np.uint8) * 255)
    small = im.resize((im.width // 4 + 2, im.height // 4 + 2), Image.Resampling.NEAREST)
    padded = Image.new("L", (small.width + 2, small.height + 2), 255)
    padded.paste(small, (1, 1))
    ImageDraw.floodfill(padded, (0, 0), 128)
    mark = padded.crop((1, 1, small.width + 1, small.height + 1)).resize(im.size, Image.Resampling.NEAREST)
    return empty & spread(np.asarray(mark) == 128, 4)


def visible_back_hair(ref, others):
    """原圖上沒有被其他部件蓋住、也不是背景的地方，其餘塗成洋紅色。"""
    covered = np.zeros(ref.size[::-1], bool)
    for im in others:
        covered |= alpha_of(im) > 127
    rgb = rgb_on_white(ref)
    empty = blank(ref)
    keep = ~spread(outside(empty), 2) & ~spread(covered, 3)
    # 髮絲之間圍住的白底也要去掉；白色佔很多時可能是白髮，就不動
    gap = keep & empty
    if gap.sum() < keep.sum() * 0.3:
        keep &= ~spread(spread(gap, -2), 4)
    keep = spread(spread(keep, -3), 4) & keep          # 去掉部件邊緣留下的細線和小點
    out = rgb.astype(np.uint8)
    out[~keep] = (255, 0, 255)
    return Image.fromarray(out), keep


# ---- 眼珠 ----

def fit_ellipse(found, seen, ratio):
    """找和看得見的形狀最吻合的橢圓，ratio 是預期的高除以寬。回傳 (cx, cy, 半寬, 高寬比)。"""
    ys, xs = np.nonzero(seen)
    dark = found[ys, xs]
    keep = np.random.default_rng(0).permutation(len(ys))[:6000]
    ys, xs, dark = ys[keep], xs[keep], dark[keep]

    def miss(e):
        inside = np.hypot((xs - e[0]) / e[2], (ys - e[1]) / (e[2] * e[3])) < 1
        # 沒蓋到的地方會露出白縫，比多蓋一點明顯，所以罰得比較重
        wrong = 3 * (dark & ~inside).sum() + (inside & ~dark).sum()
        return wrong / dark.sum() + 0.3 * abs(e[3] - ratio)

    x, y = xs[dark], ys[dark]
    half = (np.percentile(x, 98) - np.percentile(x, 2)) / 2
    middle = (np.percentile(x, 98) + np.percentile(x, 2)) / 2
    starts = [(middle, np.percentile(y, 98) - k * half * ratio, half, ratio) for k in (0.6, 0.8, 1, 1.2)]
    ends = []
    for best in starts:
        for size in (half / 4, half / 8, half / 16, 1):
            steps = [(size, 0, 0, 0), (0, size, 0, 0), (0, 0, size, 0), (0, 0, 0, size / half),
                     (0, size, size, 0), (0, size, -size, 0), (size, 0, size, 0), (-size, 0, size, 0)]
            for _ in range(30):
                tries = [tuple(b + s * v for b, v in zip(best, step)) for step in steps for s in (1, -1)]
                tries = [e for e in tries if half * 0.7 < e[2] < half * 1.5 and 0.9 <= e[3] <= 1.6]
                new = min(tries + [best], key=miss)
                if miss(new) >= miss(best):
                    break
                best = new
        ends.append(best)
    return min(ends, key=miss)


def iris_miss(iris, white, above, ref_rgb):
    """看得見的眼睛範圍裡，有多少比例和原圖不同。看不到眼睛時回傳 None。"""
    seen = alpha_of(white) > 127
    for im in above:
        seen &= alpha_of(im) <= COVER
    if seen.sum() < 200:
        return None
    eye = Image.new("RGBA", iris.size, "white")
    eye.alpha_composite(white)
    eye.alpha_composite(iris)
    wrong = np.abs(rgb_on_white(eye).astype(int) - ref_rgb.astype(int)).max(axis=2) > MATCH
    # 眼白上的眼皮陰影和原圖不同，但不是眼珠的錯
    white_color = np.median(rgb_on_white(white)[alpha_of(white) > 250], axis=0)
    dist = np.abs(ref_rgb - white_color).max(axis=2)
    shadow = (alpha_of(iris) < 128) & (dist < np.percentile(dist[seen], 90) * 0.4)
    return float((wrong & ~shadow)[seen].mean())


def repair_iris(iris, white, above, ref_rgb):
    """用原圖看得見的部分重做眼珠，被遮住的地方由旁邊的顏色延伸過去。看不清楚回傳 None。

    AI 畫的眼珠只用來知道大概的位置和高寬比；直接拼貼會有接縫。
    """
    boxes = [solid_box(im) for im in (iris, white)]
    if None in boxes:
        return None
    # 只算眼睛附近，速度快很多
    x0, y0 = (max(min(b[i] for b in boxes) - 60, 0) for i in (0, 1))
    x1, y1 = (min(max(b[i] for b in boxes) + 60, iris.size[i - 2]) for i in (2, 3))
    box = (x0, y0, x1, y1)
    done = _repair(iris.crop(box), white.crop(box), [im.crop(box) for im in above], ref_rgb[y0:y1, x0:x1])
    if done is None:
        return None
    out = Image.new("RGBA", iris.size)
    out.paste(done, box[:2])
    return out


def _repair(iris, white, above, ref_rgb):
    ia = alpha_of(iris)
    covered = np.zeros(ia.shape, bool)
    for im in above:
        covered |= alpha_of(im) > COVER
    # 眼白邊緣有眼線，遮住的東西邊緣有混色，都不能算
    seen = spread(alpha_of(white) > 127, -4) & ~spread(covered, 2)
    box = solid_box(iris)
    core = seen & spread(ia > 127, -6)
    if box is None or core.sum() < 100:
        return None
    rgb = ref_rgb.astype(float)
    # 眼白可能整個被遮住，所以先看眼白部件的顏色，原圖有露出來才改用原圖的
    white_color = np.median(rgb_on_white(white)[alpha_of(white) > 250], axis=0)
    shown = seen & (np.abs(rgb - white_color).max(axis=2) < 40)
    if shown.sum() >= 100:
        white_color = np.median(rgb[shown], axis=0)
    dist = np.abs(rgb - white_color).max(axis=2)
    # 眼珠可能很淡，所以門檻跟著它較深的地方走；太低會把眼白上的眼皮陰影也算進來
    dark = np.percentile(dist[core], 90)
    level = dark * 0.4
    pad = (box[2] - box[0]) // 4
    near = np.zeros(ia.shape, bool)
    near[max(box[1] - pad, 0):box[3] + pad, max(box[0] - pad, 0):box[2] + pad] = True
    found = seen & near & (dist > level)
    found = spread(spread(found, -1), 1) & found
    if dark < 50 or found.sum() < 200:
        return None

    # 眼珠做成完整的橢圓
    ratio = float(np.clip((box[3] - box[1]) / (box[2] - box[0]), 1.2, 1.4))
    # 眼珠中間可能淡得像眼白，同一列左右兩邊的深色之間都算眼珠
    filled = np.maximum.accumulate(found, axis=1) & np.maximum.accumulate(found[:, ::-1], axis=1)[:, ::-1] & seen
    # 前面避開了邊緣，這裡把緊鄰眼珠的那一圈加回來，不然兩側會露出白縫
    edge = (alpha_of(white) > 127) & ~covered & ~seen
    rim = edge & spread(filled, 6) & (dist > level)
    cx, cy, r, ratio = fit_ellipse(filled | rim, seen | edge, ratio)
    yy, xx = np.mgrid[:ia.shape[0], :ia.shape[1]]
    d = np.hypot((xx - cx) / r, (yy - cy) / (r * ratio))
    shape = np.clip((1 - d) * r + 0.5, 0, 1)

    # 橢圓裡看得見的都用原圖。眼珠可能很淡，所以不能只挑深色的地方
    real = seen & (d < 1) & ((d < 0.9) | filled)
    # 其他地方的顏色從看得見的地方延伸過去，越近影響越大；高光和花紋不延伸
    middle = np.median(rgb[real], axis=0)
    source = spread(real, -2) & (np.abs(rgb - middle).max(axis=2) < 60)
    if source.sum() < 100:
        source = real
    total, weight = np.zeros(rgb.shape), np.zeros(ia.shape)
    for width, part in ((r * 0.1, 1), (r * 0.3, 0.05), (r, 0.002)):
        weight += part * blur(source, width)
        total += part * np.dstack([blur(rgb[..., c] * source, width) for c in range(3)])
    color = np.where(weight[..., None] > 1e-7, total / np.maximum(weight, 1e-7)[..., None], middle)
    color *= 1 - 0.4 * np.clip((d - 0.9) / 0.1, 0, 1)[..., None]
    # 量形狀時避開了睫毛旁邊，上色要一直用原圖到睫毛邊，花紋才不會斷
    close = spread(alpha_of(white) > 127, -4) & ~covered & spread(real, 4) & (d < 1)
    mix = np.maximum(np.minimum(blur(spread(real, -1), 1.2), real), close)[..., None]
    color = color * (1 - mix) + rgb * mix
    return Image.fromarray(np.dstack([color, shape * 255]).round().clip(0, 255).astype(np.uint8))


def blur(values, radius):
    """高斯模糊。"""
    size = int(np.ceil(radius * 3))
    kernel = np.exp(-0.5 * (np.arange(-size, size + 1) / radius) ** 2)
    kernel /= kernel.sum()
    out = np.pad(values.astype(float), size)
    out = np.apply_along_axis(np.convolve, 0, out, kernel, "same")
    out = np.apply_along_axis(np.convolve, 1, out, kernel, "same")
    return out[size:-size, size:-size]
