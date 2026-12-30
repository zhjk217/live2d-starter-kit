"""python -m unittest discover tests"""
import ast
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kit
import retouch

kit.LANG = "zh"      # 測試比對中文訊息，不受系統語言影響

SIZE = (80, 80)


def block(color, box):
    im = Image.new("RGBA", SIZE)
    im.paste(color, box)
    return im


class KitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "parts").mkdir()
        self.parts = {
            "back hair": block((80, 90, 160, 255), (10, 5, 70, 75)),
            "face": block((255, 220, 200, 255), (20, 20, 60, 70)),
            "irides-r": block((30, 60, 90, 255), (25, 35, 33, 45)),
            "irides-l": block((30, 60, 90, 255), (47, 35, 55, 45)),
        }
        ref = Image.new("RGBA", SIZE)
        for name, im in self.parts.items():
            im.save(self.dir / "parts" / f"{name}.png")
            ref.alpha_composite(im)
        ref.save(self.dir / "reference.png")
        self.order(list(self.parts))

    def order(self, names):
        (self.dir / "layers.json").write_text(json.dumps({"layers_back_to_front": names}), encoding="utf-8")

    def run_cmd(self, fn):
        """回傳 (輸出, 錯誤訊息或 None)。"""
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                fn(self.dir)
        except SystemExit as e:
            return out.getvalue(), str(e.code)
        return out.getvalue(), None

    def put(self, name, im):
        im.save(self.dir / "parts" / f"{name}.png")

    def test_build_matches_reference(self):
        out, err = self.run_cmd(kit.cmd_build)
        self.assertIsNone(err)
        self.assertIn("0.00%", out)
        names, _ = kit.flatten_psd(self.dir / "out" / "character.psd")
        self.assertEqual(names, list(self.parts))

    def test_lang_option_switches_messages(self):
        self.addCleanup(setattr, kit, "LANG", kit.LANG)
        self.addCleanup(setattr, sys, "argv", sys.argv)
        for lang, text in (("en", "Check passed, 4 layers"), ("zh", "檢查通過，共 4 層")):
            sys.argv = ["kit.py", "check", str(self.dir), "--lang", lang]
            out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
            with contextlib.redirect_stdout(out):
                kit.main()
            out.seek(0)
            self.assertIn(text, out.read())

    def test_every_message_has_english(self):
        source = Path(kit.__file__).read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "msg":
                english = ast.get_source_segment(source, node.args[1])
                self.assertTrue(english.isascii(), english)
            elif isinstance(node, ast.Call) and ast.unparse(node.func) in ("print", "sys.exit"):
                for arg in node.args:
                    if isinstance(arg, (ast.Constant, ast.JoinedStr)):
                        self.assertTrue(ast.unparse(arg).isascii(), ast.unparse(arg))

    def test_moved_part_fails(self):
        self.put("face", block((255, 220, 200, 255), (26, 20, 66, 70)))
        self.assertIn("差太多", self.run_cmd(kit.cmd_build)[1])

    def test_wrong_order_fails(self):
        self.order(["face", "back hair", "irides-r", "irides-l"])
        self.assertIn("差太多", self.run_cmd(kit.cmd_build)[1])

    def test_left_right_swapped(self):
        self.put("irides-l", self.parts["irides-r"])
        self.put("irides-r", self.parts["irides-l"])
        self.assertIn("左右相反", self.run_cmd(kit.cmd_check)[0])

    def test_bad_pngs(self):
        self.put("face", Image.new("RGB", SIZE, "white"))
        self.put("back hair", Image.new("RGBA", (40, 40), "red"))
        self.put("irides-r", Image.new("RGBA", SIZE))
        out, err = self.run_cmd(kit.cmd_check)
        self.assertIn("有 3 個錯誤", err)
        for text in ("沒有透明背景", "和原圖", "是空的"):
            self.assertIn(text, out)

    def test_broken_files_give_plain_messages(self):
        (self.dir / "parts" / "face.png").write_text("hi")
        self.put("back hair", Image.new("RGBA", SIZE, "white"))
        (self.dir / "parts" / "irides-l.png").rename(self.dir / "parts" / "Irides-l.png")
        out, err = self.run_cmd(kit.cmd_build)
        self.assertIn("有 3 個錯誤", err)
        for text in ("face.png 打不開", "背景沒去乾淨", "缺少 irides-l.png"):
            self.assertIn(text, out)
        self.assertFalse((self.dir / "out").exists())

    def test_hand_edited_layers_json(self):
        path = self.dir / "layers.json"
        text = path.read_text(encoding="utf-8")
        path.write_text(text, encoding="utf-8-sig")
        self.assertIsNone(self.run_cmd(kit.cmd_check)[1])
        path.write_text(text.replace("]", ",]"), encoding="utf-8")
        self.assertIn("格式不對", self.run_cmd(kit.cmd_check)[1])

    def test_init_orders_and_never_overwrites(self):
        self.assertIn("不覆蓋", self.run_cmd(kit.cmd_init)[1])
        (self.dir / "layers.json").unlink()
        self.put("blob", self.parts["face"])
        self.put("eyewhite line-r", self.parts["face"])      # 下眼線要在眼珠前面
        out, err = self.run_cmd(kit.cmd_init)
        self.assertIsNone(err)
        self.assertIn("認不得「blob」", out)
        names = json.loads((self.dir / "layers.json").read_text(encoding="utf-8"))["layers_back_to_front"]
        self.assertEqual(names, ["back hair", "face", "irides-l", "irides-r", "eyewhite line-r", "blob"])

    def raw(self, name, *boxes, bg=(255, 0, 255), size=SIZE):
        (self.dir / "raw").mkdir(exist_ok=True)
        im = Image.new("RGB", size, bg)
        for box in boxes:
            im.paste((30, 60, 90), box)
        im.save(self.dir / "raw" / name)

    def test_key_removes_magenta_and_splits_pairs(self):
        self.raw("nose.png", (60, 60, 100, 100), size=(160, 160))
        self.raw("eyebrow-lr.jpg", (20, 20, 32, 28), (48, 20, 60, 28))
        self.assertIsNone(self.run_cmd(kit.cmd_key)[1])
        nose = Image.open(self.dir / "parts" / "nose.png")
        self.assertEqual((nose.size, nose.getpixel((40, 40)), nose.getpixel((5, 5))[3]), (SIZE, (30, 60, 90, 255), 0))
        right, left = (Image.open(self.dir / "parts" / f"eyebrow-{s}.png") for s in "rl")
        self.assertEqual([right.getpixel((26, 24))[3], right.getpixel((54, 24))[3]], [255, 0])
        self.assertEqual([left.getpixel((26, 24))[3], left.getpixel((54, 24))[3]], [0, 255])

    def test_key_reports_problems_and_never_overwrites(self):
        self.raw("face.png", (20, 20, 60, 60))
        self.raw("neck.png", (20, 20, 60, 60), bg=(255, 255, 255))
        self.raw("eyelash-lr.png", (20, 20, 60, 60))
        before = (self.dir / "parts" / "face.png").read_bytes()
        out, err = self.run_cmd(kit.cmd_key)
        self.assertIn("有 2 張沒有完成", err)
        for text in ("face.png 已經存在", "neck.png 的背景不是透明", "切不開"):
            self.assertIn(text, out)
        self.assertEqual((self.dir / "parts" / "face.png").read_bytes(), before)

    def test_key_rejects_uneven_pair_and_warns_on_purple(self):
        self.raw("eyebrow-lr.png", (20, 40, 32, 52), (75, 2, 77, 4))
        self.raw("neck.png", (20, 20, 60, 60))
        im = Image.open(self.dir / "raw" / "neck.png")
        im.paste((150, 60, 200), (20, 20, 60, 60))
        im.save(self.dir / "raw" / "neck.png")
        out, err = self.run_cmd(kit.cmd_key)
        self.assertIn("切不開", out)
        self.assertIn("neck.png 有一塊變成半透明", out)
        self.assertIn("有 1 張沒有完成", err)

    def test_key_accepts_part_touching_edges(self):
        self.raw("topwear.png", (0, 40, 80, 80))
        self.run_cmd(kit.cmd_key)
        self.assertTrue((self.dir / "parts" / "topwear.png").exists())

    def test_key_resizes_and_splits_transparent_input(self):
        (self.dir / "raw").mkdir(exist_ok=True)
        big = (SIZE[0] * 2, SIZE[1] * 2)
        im = Image.new("RGBA", big)
        im.paste((150, 40, 160, 255), (20, 40, 60, 80))
        im.paste((150, 40, 160, 255), (100, 40, 140, 80))
        im.save(self.dir / "raw" / "ears-lr.png")
        Image.new("RGBA", big).save(self.dir / "raw" / "nose.png")
        out, err = self.run_cmd(kit.cmd_key)
        for side, x in (("r", 20), ("l", 60)):
            part = Image.open(self.dir / "parts" / f"ears-{side}.png")
            self.assertEqual(part.size, SIZE)
            self.assertEqual(part.getpixel((x, 30)), (150, 40, 160, 255))
            self.assertEqual(part.getpixel((80 - x, 30))[3], 0)
        self.assertIn("nose.png 是空的", out)
        self.assertIn("有 1 張沒有完成", err)

    def test_key_reports_part_that_is_only_faint_dots(self):
        (self.dir / "raw").mkdir(exist_ok=True)
        im = Image.new("RGBA", SIZE)
        im.putpixel((40, 40), (0, 0, 0, 40))
        im.save(self.dir / "raw" / "nose.png")
        out, err = self.run_cmd(kit.cmd_key)
        self.assertIn("nose.png 只有幾乎看不見的淡點", out)
        self.assertIn("有 1 張沒有完成", err)
        self.assertFalse((self.dir / "parts" / "nose.png").exists())

    def test_16_bit_gray_and_huge_images(self):
        path = self.dir / "gray.png"
        Image.fromarray(np.full((4, 4), 128 << 8, np.uint16)).save(path)
        self.assertEqual(kit.open_png(path).convert("RGB").getpixel((0, 0)), (128, 128, 128))
        self.addCleanup(setattr, Image, "MAX_IMAGE_PIXELS", Image.MAX_IMAGE_PIXELS)
        Image.MAX_IMAGE_PIXELS = 100
        self.assertIn("太大", self.run_cmd(kit.cmd_check)[1])

    def test_build_reports_locked_comparison(self):
        with mock.patch.object(kit, "compare", side_effect=PermissionError(13, "denied", "compare.png")):
            self.assertIn("compare.png 不能寫入", self.run_cmd(kit.cmd_build)[1])

    def test_failed_save_points_to_backup(self):
        with mock.patch.object(Image.Image, "save", side_effect=PermissionError(13, "denied")):
            with self.assertRaises(SystemExit) as stop:
                kit.save_parts(self.dir, "align", {"face": self.parts["face"]})
        self.assertIn("01-align", str(stop.exception.code))
        self.assertTrue((self.dir / "backup" / "01-align" / "parts" / "face.png").exists())

    def test_bad_layer_names_and_lists(self):
        self.put("臉", self.parts["face"])
        self.put("irides-lr", self.parts["face"])
        self.order(["臉", "irides-lr"])
        out, err = self.run_cmd(kit.cmd_build)
        self.assertIn("有 2 個錯誤", err)
        self.assertIn("只能用英文", out)
        for bad in (None, [], [1], "face"):
            self.order(bad)
            self.assertIn("格式不對", self.run_cmd(kit.cmd_check)[1])
        (self.dir / "reference.png").write_text("hi")
        self.raw("neck.png", (20, 20, 60, 60))
        self.assertIn("打不開", self.run_cmd(kit.cmd_key)[1])



class RetouchTest(unittest.TestCase):
    def test_drop_specks_keeps_parts_and_soft_blush(self):
        a = np.zeros((200, 200, 4), np.uint8)
        a[90:100, 60:120] = (0, 0, 0, 255)          # 睫毛
        a[88:90, 60:120] = (0, 0, 0, 40)            # 睫毛的淡邊
        a[140:170, 60:100] = (255, 120, 120, 40)    # 整片很淡的腮紅
        a[60:63, 20:180] = (90, 60, 60, 50)         # 很淡的細線
        want = a.copy()
        a[3, 5] = a[190, 195] = (9, 9, 9, 2)        # 看不見的散點
        a[20:22, 150:152] = (9, 9, 9, 49)           # 比較明顯的小點
        got = np.asarray(retouch.drop_specks(Image.fromarray(a)))
        self.assertTrue((got == want).all())

    """用畫出來的簡單角色測四個修圖指令。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "parts").mkdir()
        size = (400, 500)
        rng = np.random.default_rng(1)

        def part(draw):
            im = Image.new("RGBA", size)
            draw(ImageDraw.Draw(im))
            return im

        def hair(d):
            d.rectangle((100, 40, 300, 130), fill=(90, 60, 50, 255))
            for x, y in rng.integers((100, 40), (290, 120), (60, 2)).tolist():
                d.line((x, y, x + 9, y + 9), fill=(200, 150, 120, 255), width=2)

        self.parts = {
            "back hair": part(lambda d: d.rectangle((60, 60, 340, 460), fill=(60, 40, 90, 255))),
            "face": part(lambda d: d.ellipse((110, 60, 290, 320), fill=(255, 220, 200, 255))),
            "front hair": part(hair),
        }
        for side, x in (("r", 155), ("l", 245)):
            self.parts[f"eyewhite-{side}"] = part(lambda d: d.ellipse((x - 32, 165, x + 32, 215), fill=(235, 235, 235, 255)))
            self.parts[f"irides-{side}"] = part(lambda d: d.ellipse((x - 16, 168, x + 16, 212), fill=(40, 70, 150, 255)))
        self.save()

    def save(self):
        order = ["back hair", "face", "eyewhite-r", "eyewhite-l", "irides-r", "irides-l", "front hair"]
        ref = Image.new("RGBA", (400, 500), "white")
        for n in order:
            self.parts[n].save(self.dir / "parts" / f"{n}.png")
            ref.alpha_composite(self.parts[n])
        ref.save(self.dir / "reference.png")
        (self.dir / "layers.json").write_text(json.dumps({"layers_back_to_front": order}), encoding="utf-8")

    def run_cmd(self, command, angle=None, chin=None):
        """回傳 (輸出, 錯誤訊息或空字串)。"""
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                getattr(kit, f"cmd_{command}")(self.dir, SimpleNamespace(angle=angle, chin=chin))
        except SystemExit as e:
            return out.getvalue(), str(e.code)
        return out.getvalue(), ""

    def part(self, name):
        return kit.open_png(self.dir / "parts" / f"{name}.png")

    def test_align_moves_only_what_it_can_prove(self):
        retouch.move(self.parts["front hair"], 7, -5).save(self.dir / "parts" / "front hair.png")
        flat = retouch.move(self.parts["back hair"], 6, 0)
        flat.save(self.dir / "parts" / "back hair.png")
        out, err = self.run_cmd("align")
        self.assertEqual(err, "")
        self.assertIn("front hair：往左 7 像素、往下 5 像素", out)
        self.assertIn("移動了 1 個部件", out)
        self.assertEqual(self.part("front hair").tobytes(), self.parts["front hair"].tobytes())
        self.assertEqual(self.part("back hair").tobytes(), flat.tobytes())
        self.assertTrue((self.dir / "backup" / "01-align" / "parts" / "front hair.png").exists())
        self.assertIn("移動了 0 個部件", self.run_cmd("align")[0])

    def test_straighten_levels_the_eyes_once(self):
        tilted = {n: retouch.straighten(im, -6, (200, 320), 220) for n, im in self.parts.items()}
        self.parts = tilted
        self.save()
        out, err = self.run_cmd("straighten")
        self.assertEqual(err, "")
        self.assertIn("還歪 0.", out)
        self.assertLess(abs(retouch.eye_tilt({n: self.part(n) for n in self.parts})), 0.5)
        self.assertTrue((self.dir / "backup" / "01-straighten" / "reference.png").exists())
        self.assertIn("不用轉", self.run_cmd("straighten")[0])

    def test_straighten_needs_a_way_to_measure(self):
        for name in self.parts:
            (self.dir / "parts" / f"{name}.png").unlink()
        self.assertIn("--angle", self.run_cmd("straighten")[1])
        self.assertIn("--chin", self.run_cmd("straighten", angle=5)[1])
        self.assertEqual(self.run_cmd("straighten", angle=5, chin=320)[1], "")

    def test_eye_tilt_skips_empty_layers(self):
        eye = block((0, 0, 0, 255), (25, 35, 33, 45))
        self.assertIsNone(retouch.eye_tilt({"eyelash-r": eye, "eyelash-l": Image.new("RGBA", SIZE)}))

    def test_backhair_never_overwrites(self):
        path = self.dir / "back_hair_visible.png"
        path.write_text("mine")
        self.assertIn("已經存在", self.run_cmd("backhair")[1])
        self.assertEqual(path.read_text(), "mine")

    def test_backhair_keeps_only_visible_hair(self):
        self.assertEqual(self.run_cmd("backhair")[1], "")
        im = kit.open_png(self.dir / "back_hair_visible.png")
        self.assertEqual(im.getpixel((80, 300)), (60, 40, 90))
        for outside_hair in ((10, 10), (200, 250), (200, 80)):
            self.assertEqual(im.getpixel(outside_hair), (255, 0, 255))

    def test_eyes_restores_shape_and_color(self):
        im = Image.new("RGBA", (400, 500))
        ImageDraw.Draw(im).ellipse((144, 170, 164, 210), fill=(90, 90, 200, 255))     # 太窄、顏色不對
        im.save(self.dir / "parts" / "irides-r.png")
        out, err = self.run_cmd("eyes")
        self.assertEqual(err, "")
        self.assertIn("畫面右邊的眼珠和原圖對得上，沒有修改", out)
        self.assertTrue((self.dir / "backup" / "01-eyes" / "parts" / "irides-r.png").exists())
        fixed = np.asarray(self.part("irides-r")).astype(int)
        target = np.asarray(self.parts["irides-r"]).astype(int)
        self.assertLess(((fixed[..., 3] > 127) != (target[..., 3] > 127)).sum(), (target[..., 3] > 127).sum() * 0.05)
        self.assertLess(np.abs(fixed[190, 155, :3] - target[190, 155, :3]).max(), 5)
        self.assertNotIn("修好了", self.run_cmd("eyes")[0])

    def test_eyes_covers_visible_iris_when_no_white_is_visible(self):
        # 上半被瀏海遮住、看得見的地方全是眼珠，而且眼珠有深有淺
        def iris(d):
            d.ellipse((115, 150, 195, 254), fill=(30, 34, 80, 255))
            d.ellipse((135, 205, 165, 235), fill=(90, 90, 150, 255))

        for name, draw in (("irides-r", iris), ("eyewhite-r", lambda d: d.ellipse((125, 165, 185, 240), fill=(235, 235, 235, 255))),
                           ("front hair", lambda d: d.rectangle((100, 40, 300, 199), fill=(90, 60, 50, 255)))):
            im = Image.new("RGBA", (400, 500))
            draw(ImageDraw.Draw(im))
            self.parts[name] = im
        self.save()
        bad = Image.new("RGBA", (400, 500))
        ImageDraw.Draw(bad).ellipse((125, 170, 165, 225), fill=(60, 70, 160, 255))
        bad.save(self.dir / "parts" / "irides-r.png")
        self.assertIn("畫面左邊的眼珠修好了", self.run_cmd("eyes")[0])
        fixed = np.asarray(self.part("irides-r"))[..., 3] > 127
        eye = np.asarray(self.parts["eyewhite-r"])[..., 3] > 127
        eye[:200] = False
        self.assertLess((eye & ~fixed).sum(), eye.sum() * 0.05)

    def test_eyes_ignores_eyelid_shadow_and_specks(self):
        # 眼白上緣有一條眼皮陰影，圖上還有幾乎看不見的散點，眼珠都不能因此變寬
        layers = {"irides-r": lambda d: d.ellipse((134, 165, 176, 225), fill=(50, 50, 55, 255)),
                  "eyewhite-r": lambda d: (d.ellipse((105, 170, 205, 220), fill=(255, 255, 255, 255)),
                                           d.rectangle((110, 188, 200, 193), fill=(195, 190, 195, 255)))}
        for name, draw in layers.items():
            self.parts[name] = Image.new("RGBA", (400, 500))
            draw(ImageDraw.Draw(self.parts[name]))
        self.save()
        bad = Image.new("RGBA", (400, 500))
        ImageDraw.Draw(bad).ellipse((134, 165, 176, 225), fill=(150, 60, 60, 255))
        for xy in ((2, 2), (390, 490)):
            bad.putpixel(xy, (0, 0, 0, 5))
        bad.save(self.dir / "parts" / "irides-r.png")
        self.assertIn("畫面左邊的眼珠修好了", self.run_cmd("eyes")[0])
        box = self.part("irides-r").getchannel("A").point(lambda a: 255 * (a > 127)).getbbox()
        self.assertLess(box[2] - box[0], 50)
        # 眼珠本來就對的時候，不能因為陰影就去修它
        self.parts["irides-r"].save(self.dir / "parts" / "irides-r.png")
        self.assertIn("畫面左邊的眼珠和原圖對得上，沒有修改", self.run_cmd("eyes")[0])

    def test_backhair_accepts_light_gray_paper(self):
        ref = np.asarray(kit.open_png(self.dir / "reference.png")).copy()
        ref[(ref[..., :3] == 255).all(axis=2)] = (242, 242, 242, 255)
        Image.fromarray(ref).save(self.dir / "reference.png")
        self.assertEqual(self.run_cmd("backhair")[1], "")
        im = kit.open_png(self.dir / "back_hair_visible.png")
        self.assertEqual(im.getpixel((10, 10)), (255, 0, 255))
        self.assertEqual(im.getpixel((80, 300)), (60, 40, 90))


if __name__ == "__main__":
    unittest.main()
