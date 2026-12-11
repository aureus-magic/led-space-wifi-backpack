"""Offline tests for ledpack.py: no backpack and no network needed."""
import contextlib
import io
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import ledpack  # noqa: E402

try:
    import PIL  # noqa: F401
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


def ppm(w, h, rgb=(255, 0, 0)):
    return b"P6\n%d %d\n255\n" % (w, h) + bytes(rgb) * (w * h)


def bmp24(pixels, top_down=False):
    """pixels: rows from the top, each a list of (r, g, b) -> uncompressed 24-bit BMP."""
    h, w = len(pixels), len(pixels[0])
    stride = (w * 3 + 3) // 4 * 4
    rows = pixels if top_down else pixels[::-1]
    data = b"".join(b"".join(bytes((b, g, r)) for r, g, b in row).ljust(stride, b"\0") for row in rows)
    info = struct.pack("<IiiHHIIiiII", 40, w, -h if top_down else h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    return b"BM" + struct.pack("<IHHI", 14 + len(info) + len(data), 0, 0, 14 + len(info)) + info + data


def parse(argv):
    """main() with run() replaced: returns the checked arguments; nothing is sent."""
    with mock.patch.object(sys, "argv", ["ledpack"] + argv), mock.patch.object(ledpack, "run") as run:
        ledpack.main()
    return run.call_args[0][0]


def run_cmd(argv, light=b"\x00\x0f"):
    """main() with the network functions replaced: returns the calls without the clock setting."""
    calls = []
    with mock.patch.object(sys, "argv", ["ledpack"] + argv), \
            mock.patch.object(ledpack, "send", lambda h, nodes, **k: calls.append(("send", nodes))), \
            mock.patch.object(ledpack, "set_", lambda h, tlv, **k: calls.append(("set", tlv, k.get("ok", (0,))))), \
            mock.patch.object(ledpack, "get", lambda h, name: (ledpack.GET[name], light)), \
            contextlib.redirect_stdout(io.StringIO()):
        ledpack.main()
    return [c for c in calls if not (c[0] == "set" and c[1][:2] == b"\x05\x09")]


class TempDir(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def file(self, name, data):
        path = os.path.join(self.tmp.name, name)
        with open(path, "wb") as fh:
            fh.write(data)
        return path


class SelfTest(unittest.TestCase):
    def test_selftest_command(self):
        out = subprocess.run([sys.executable, os.path.join(ROOT, "ledpack.py"), "selftest"],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("selftest ok", out.stdout)

    def test_version(self):
        out = subprocess.run([sys.executable, os.path.join(ROOT, "ledpack.py"), "--version"],
                             capture_output=True, text=True, timeout=60)
        self.assertIn(ledpack.__version__, out.stdout)


class Frames(unittest.TestCase):
    def test_frame_round_trip(self):
        f = ledpack.frame(2, b"\x06\x02\x00\x08")
        self.assertEqual(f[:2], b"\xaa\x55")
        self.assertEqual(struct.unpack_from("<H", f, 4)[0], len(f) - 6)
        self.assertEqual(struct.unpack_from("<H", f, len(f) - 2)[0], sum(f[:-2]) & 0xFFFF)
        self.assertEqual(ledpack.unframe(f), (ledpack.SNO, 2, b"\x06\x02\x00\x08"))

    def test_reply_with_bad_checksum_is_rejected(self):
        f = bytearray(ledpack.frame(0x82, b"\x00\x01\x02"))
        f[8] = 0x81  # a reply type: the checksum is checked
        f[-1] ^= 0xFF
        with self.assertRaises(ValueError):
            ledpack.unframe(bytes(f))

    def test_play_commands(self):
        self.assertEqual(ledpack.play(1), bytes.fromhex("1806020100 01 ff7f".replace(" ", "")))
        self.assertEqual(ledpack.play(1, seconds=5), bytes.fromhex("18060201000105 00".replace(" ", "")))
        self.assertEqual(ledpack.play(1, loops=3), bytes.fromhex("18060201000003 00".replace(" ", "")))

    def test_gamma_table(self):
        self.assertEqual(len(ledpack.GAMMA), 256)
        self.assertEqual((ledpack.GAMMA[0], ledpack.GAMMA[255] >> 3), (0, 31))  # the app's table: 255 -> 254
        self.assertEqual(list(ledpack.GAMMA), sorted(ledpack.GAMMA))


class RawImages(TempDir):
    def test_ppm_exact_size(self):
        self.assertEqual(ledpack.raw_rgb(ppm(64, 64), 64, 64), b"\xff\x00\x00" * 4096)

    def test_ppm_wrong_size(self):
        self.assertIsNone(ledpack.raw_rgb(ppm(32, 32), 64, 64))

    def test_bmp_bottom_up_and_top_down(self):
        px = [[(1, 2, 3), (4, 5, 6), (7, 8, 9)], [(10, 11, 12), (13, 14, 15), (16, 17, 18)]]
        want = bytes(range(1, 19))
        self.assertEqual(ledpack.raw_rgb(bmp24(px), 3, 2), want)
        self.assertEqual(ledpack.raw_rgb(bmp24(px, top_down=True), 3, 2), want)

    def test_load_frames_ppm(self):
        path = self.file("p.ppm", ppm(16, 16, (0, 255, 0)))
        self.assertEqual(ledpack.load_frames(path, 16, 16), [(b"\x00\xff\x00" * 256, None)])

    def test_missing_file(self):
        with self.assertRaises(OSError):
            ledpack.load_frames(os.path.join(self.tmp.name, "missing.png"))


@unittest.skipUnless(HAVE_PIL, "Pillow is not installed")
class PillowImages(TempDir):
    def test_wide_image_is_fitted_and_centered(self):
        from PIL import Image
        path = os.path.join(self.tmp.name, "wide.png")
        Image.new("RGB", (100, 50), (255, 0, 0)).save(path)
        (rgb, delay), = ledpack.load_frames(path)
        self.assertIsNone(delay)
        row = lambda y: rgb[y * 192:(y + 1) * 192]  # noqa: E731
        self.assertEqual(row(0), b"\x00" * 192)  # black bar
        self.assertEqual(row(32), b"\xff\x00\x00" * 64)
        self.assertEqual(row(63), b"\x00" * 192)

    def test_transparency_becomes_black(self):
        from PIL import Image
        path = os.path.join(self.tmp.name, "alpha.png")
        Image.new("RGBA", (64, 64), (255, 255, 255, 0)).save(path)
        self.assertEqual(ledpack.load_frames(path)[0][0], b"\x00" * 64 * 64 * 3)

    def test_animated_gif_delays(self):
        from PIL import Image
        path = os.path.join(self.tmp.name, "anim.gif")
        frames = [Image.new("RGB", (64, 64), c) for c in ((255, 0, 0), (0, 255, 0), (0, 0, 255))]
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=[50, 0, 200], loop=0)
        a = parse(["image", path])
        self.assertEqual(len(a.frames), 3)
        self.assertEqual(a.delays, [50, 100, 200])  # 10 ms or less counts as 100 ms, like web browsers


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("sips"), "needs macOS sips")
class SipsImages(TempDir):
    def test_sips_fits_and_pads(self):
        path = self.file("wide.bmp", bmp24([[(255, 0, 0)] * 100] * 50))
        rgb = ledpack.sips_rgb(path, 64, 64)
        self.assertEqual(len(rgb), 64 * 64 * 3)
        self.assertEqual(rgb[:192], b"\x00" * 192)
        self.assertEqual(rgb[32 * 192:32 * 192 + 3], b"\xff\x00\x00")


class CommandLine(TempDir):
    def test_slideshow_without_delays(self):
        p = self.file("a.ppm", ppm(64, 64))
        a = parse(["image", p, p])
        self.assertEqual(len(a.frames), 2)
        self.assertIsNone(a.delays)

    def test_own_delays(self):
        p = self.file("a.ppm", ppm(64, 64))
        self.assertEqual(parse(["image", p, p, "--delay", "100", "300"]).delays, [100, 300])

    def test_delay_count_must_match(self):
        p = self.file("a.ppm", ppm(64, 64))
        with self.assertRaises(SystemExit) as cm:
            parse(["image", p, p, "--delay", "100"])
        self.assertIn("--delay", str(cm.exception.code))

    def test_bad_image_stops_before_sending(self):
        with self.assertRaises(SystemExit) as cm:
            run_cmd(["image", os.path.join(self.tmp.name, "missing.png")])
        self.assertTrue(str(cm.exception.code).startswith("error:"))

    def test_rejected_arguments(self):
        for argv, text in ((["play", "126"], "play:"), (["text", "zażółć"], "GB2312"), (["clear"], "--yes"),
                           (["order", "1:1"], "18000"), (["live", "x.ppm", "--rect", "60", "60", "8", "8"], "--rect"),
                           (["blank", "3", "0"], "blank:"), (["play", "all", "--seconds", "5"], "play N")):
            with self.subTest(argv=argv), self.assertRaises(SystemExit) as cm:
                parse(argv)
            self.assertIn(text, str(cm.exception.code))

    def test_light_writes_only_on_change(self):
        self.assertEqual(run_cmd(["light", "15"], light=b"\x00\x0f"), [])
        self.assertEqual(run_cmd(["light", "8"], light=b"\x00\x0f"), [("set", bytes([6, 2, 0, 8]), (0,))])

    def test_play_and_delete(self):
        self.assertEqual(run_cmd(["play", "all"]), [("set", ledpack.PLAY_ALL, (0, 7))])
        self.assertEqual(run_cmd(["play", "2"]), [("set", ledpack.play(1), (0,))])
        self.assertEqual(run_cmd(["delete", "2", "5"]), [("set", bytes.fromhex("0803000104"), (0,))])

    def test_image_is_sent_as_one_program(self):
        p = self.file("a.ppm", ppm(64, 64))
        calls = run_cmd(["image", p, "--pgm", "3"])
        self.assertEqual([c[0] for c in calls], ["send"])


if __name__ == "__main__":
    unittest.main()
