#!/usr/bin/env python3
"""ledpack.py - host driver for Wi-Fi LED backpacks with a 64 x 64 panel (controller EX-YW-V01S02, official app
"LED Space"). Sends the app's UDP protocol directly from a computer.

Tested with the factory firmware EXYW-A#GGMJXZ_V2.7.4#V08.

Requirements: Python 3.9 or later, standard library only. Optional: Pillow (python3 -m pip install pillow) to load
any image format at any size and all frames of animated GIF/PNG/WebP files. Without Pillow, exact-size PPM/BMP
files always work, and macOS also reads other formats through sips (first frame only).

The computer must be on the backpack's Wi-Fi network (SSID "YS..."). On macOS, when the backpack does not answer
and the Wi-Fi interface has no IPv4 address, the driver switches Wi-Fi off and on once so that macOS rejoins a
known network, then retries. If the Mac is on another network, the driver only prints a message.

Usage (python3 ledpack.py <command>; after pip install: ledpack <command>):
  selftest                          test the frame encoder and decoder, no device needed
  info                              id, firmware version, model, clock, brightness, screen state, daily timers
  get light                         any "get" query (list of names: ledpack.py get -h)
  light 8                           brightness 1..15 (15 = 100%, 8 = 25%, 1 = 6.6%); saved; clears a brightness schedule
  power off                         screen off or on (on|off); clears the screen timer; the backpack still draws power
  image photo.jpg                   show an image as program 1 (scaled to fit; see "Requirements" for formats)
  image cat.gif                     animated GIF: all frames with their own delays (Pillow)
  image a.png b.png --delay 200 200   animation from several files, own time of each animation frame in ms
  text "HELLO" --color ffff00 --anim 0   text drawn by the backpack (built-in font, GB2312)
  text "12" --update --pgm 2        replace the text of program 2 in place: ~0.3 s, no blanking
  clock "{hh}:{mm}"                 live clock on the screen
  settime                           only set the clock (every command except info/get/live/play does this too)
  live photo.png                    show an image at once, not saved, no blanking, in a window over the programs
                                    (~0.6 s)
  live icon.png --rect 24 24 16 16 --bits 3   16 x 16 window, 8 levels per color (~0.1 s)
  live --off                        remove the live window and return to the programs (play all)
  play 2 | play all                 show only program 2 / all programs in turn again (starts from the program BEFORE
                                    the current one, the first time from the last: firmware behavior)
  play next                         next program at once, then the normal change (also ends play N)
  play 2 --seconds 5                program 2 for 5 s (or --loops K times), then the normal change from the next one
  order 3 1 2:20                    new order without re-uploading: 3, 1, 2 in a loop, 10 s each (program 2: 20 s)
  order off                         end the schedule: all programs in turn again
  delete 2 5                        delete programs 2 and 5
  clear --yes                       delete ALL programs (cannot be undone)
  idscreen on|off                   show the firmware version screen / back to the programs
  blank 3 500                       black for 500 ms after every 3 programs;  blank 0 0 turns it off
Program options (image/text/clock): --pgm N (1..125, default 1, replaces that number), --anim, --speed, --stay,
--border, --loops or --seconds (how long the program plays); list of effects: ledpack.py text -h.
Examples with image files: photo.jpg, cat.gif, icon.png.

What the backpack remembers after power-off (docs/explanation/device-memory.md):
- Saved: programs, brightness, the schedule (order), text replaced with --update, the daily timers.
  Not saved: play N, the live window and the clock.
- play N lives only in RAM (after power-on the backpack plays all programs), so you can switch as often as you
  like, also as an animation: save the pictures as programs (image --pgm N) and switch with play N (the picture
  appears after ~30-90 ms).
- Brightness probably goes to flash: the driver does not send the same value twice. Do not change it constantly.
- The clock restarts at 2000-01-01 and runs 0.1% slow (~3.6 s/h), so the driver sets it with every command except
  info/get/live/play. Until a command sets it, the daily timers see the wrong time and the screen can be off or dim.
- order is the daily play_list schedule (the app does not send it): the cycle starts at 00:00 of the backpack clock
  and the first program of the list starts when you send it (+-1 s). Times from order replace program times. Only
  order off ends it. play N plays N permanently, but play all, play next and uploading a program of the schedule
  do not end it (after one program the screen returns to the schedule). A gap, a missing program and the end of
  the schedule mean the normal change from program 1.
- The live window belongs to program 1: with several programs you see it only while program 1 plays (play 1 shows
  only it). It disappears at power-off; program 1 stays.

Frame format (docs/reference/protocol.md; decoded from the Android app 1.3.5.0 and captured from the iOS app
2.5.30). Each UDP datagram is one frame. The backpack acknowledges every frame. The driver keeps 2 frames in
flight (with 3 or more the backpack drops frames):
  AA 55 | sno>>16 | len = 4+len(data)+2 | sno&0xFFFF | type C1 | sub | data (TLV: tag, length, value) | checksum
  16-bit fields are little-endian; checksum = sum of the frame bytes before it, mod 2^16;
  sub 2 = set, 3 = get, the reply is sub|0x80
Error codes of the backpack: 3 command not supported by this firmware, 6 chunk larger than 1024 B, 7 nothing to
resume (play all), 9 unknown data format (for example the palette format YSTP01), 255 rejected without a code.

Documentation: docs/ in the repository.
"""
import argparse
import datetime
import errno
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time

__version__ = "0.9.0"
PORT, LOCAL_PORT = 9090, 9001  # the app sends from port 9001; the backpack answers only to that source port
SNO = 0xFFFF0001  # like the iOS app: the frames of one operation are numbered 1, 2, ...; the backpack echoes the number
GET = {"param_net": 1, "param_gprs": 2, "param_svr": 3, "power": 4, "clock": 5, "light": 6, "dev_info": 10,
       "config_res": 26, "param_dev": 27, "baudrate": 30, "param_wifi": 32, "param_timing": 33,
       "sync": 37, "delay_start": 40, "pgm_flicker": 45, "ts_pgm_upload": 46, "rotate": 47, "bluetooth": 52}
TAG_POWER, TAG_LIGHT = 4, 6
PLAY_ALL = bytes.fromhex("18030000ff")  # all in turn, from the program before the current one (first time: the last)
NEXT = bytes.fromhex("18030100ff")  # dispatch mode 1: next program in < 0.4 s, then the normal change
CANCEL_PLAY_LIST = bytes.fromhex("2700")  # end of schedule: the current program finishes its time, then in turn
W = H = 64  # param_dev of the backpack: 00 40 00 40 00 ...
MAX_MERGED = 1152  # the Android app merges all nodes of a program into one frame if they total <= this many B
WINDOW = 2  # frames in flight: 2 = twice as fast as stop-and-wait; with 3 or more the backpack drops frames
PGM_MAX = 125  # the backpack has 128 programs (config_res), but 126..128 are temporary slots of the app
ERR = {3: "this firmware does not support the command", 6: "chunk larger than 1024 B", 7: "nothing to resume",
       9: "unknown data format", 255: "rejected without a code"}  # see docs/reference/protocol.md
NET_ERRNO = {errno.ENETUNREACH, errno.EHOSTUNREACH, errno.EHOSTDOWN, errno.EADDRNOTAVAIL}  # no route to the backpack
# entry effects (the "model" byte in 14 03 model speed-1 stay); descriptions observed with a camera
ANIM = {0: "continuous scroll left", 1: "instant", 2: "slide in from the right", 3: "slide in from the left",
        4: "slide in from the bottom", 5: "slide in from the top", 6: "reveal from the left", 7: "reveal from the top",
        8: "reveal from the right", 9: "snow (slow)", 10: "bubbles (slow)", 13: "vertical laser",
        14: "vertical laser 2", 15: "horizontal laser", 16: "curtain to the center", 17: "curtain from the center",
        18: "line to the right", 19: "line to the left", 20: "interlaced rows", 21: "interlaced rows 2",
        22: "from the edges", 23: "from the center", 24: "blinds", 25: "row by row", 27: "continuous scroll right",
        28: "column by column", 29: "horizontal lines", 30: "blink"}
# borders (15 ...): F -> kind, step mask R G B; F 1..3 dashed, 4..6 sparse dots, 7..9 blinking, 10..15 segments, 16 zigzag
BORDER = {1: (5, 15, 0, 0), 2: (5, 0, 15, 0), 3: (5, 15, 15, 0), 4: (5, 17, 0, 0), 5: (5, 0, 17, 0), 6: (5, 17, 17, 0),
          7: (3, 255, 0, 0), 8: (3, 0, 255, 0), 9: (3, 255, 255, 0)}
GAMMA = bytes(int(((i + 0.5) / 256) ** 1.6 * 256 - 0.5) for i in range(256))  # init_tb_gamma table of the app


def frame(sub, data, sno=SNO):
    f = struct.pack("<HHHHBB", 0x55AA, sno >> 16, 4 + len(data) + 2, sno & 0xFFFF, 0xC1, sub) + data
    return f + struct.pack("<H", sum(f) & 0xFFFF)


def unframe(f):
    """Frame from the network -> (sno, sub, data). An invalid frame raises ValueError with the full hex dump."""
    if len(f) < 10 or f[:2] != b"\xaa\x55":
        raise ValueError(f"not an AA55 frame: {f.hex(' ')}")
    hi, ln, lo, typ, sub = struct.unpack_from("<HHHBB", f, 2)
    if ln != len(f) - 6:
        raise ValueError(f"length field {ln}, but the frame has {len(f)} B: {f.hex(' ')}")
    if not (typ & 0x80 and len(f) > 12):  # like the app: a frame with only a header has no checksum
        return hi << 16 | lo, sub, f[10:]
    got, want = struct.unpack_from("<H", f, len(f) - 2)[0], sum(f[:-2]) & 0xFFFF
    if got != want:
        raise ValueError(f"checksum {got:#06x}, computed {want:#06x}: {f.hex(' ')}")
    return hi << 16 | lo, sub, f[10:-2]


def request(host, sub, data, sno=SNO, timeout=2.0, tries=3):
    """Stop-and-wait like the app: send, wait for a reply with the same sno, resend after a timeout."""
    # shortcut: 2 s x 3 tries (the app: 8 s x 10); measured backpack acknowledgements take 30-460 ms
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.bind(("", LOCAL_PORT))
        pkt = frame(sub, data, sno)
        for _ in range(tries):
            s.sendto(pkt, (host, PORT))
            end = time.monotonic() + timeout
            while (left := end - time.monotonic()) > 0:
                s.settimeout(left)
                try:
                    reply = s.recvfrom(1024)[0]
                except socket.timeout:
                    break
                rsno, rsub, rdata = unframe(reply)
                # skip late replies; match by kind, because every command has the same sno (a late clock ack
                # must not pass as the reply to a get)
                if rsno == sno and rsub in ((0x83,) if sub == 3 else (0x82, 0x84)):
                    return rsub, rdata
    raise TimeoutError(f"no answer from {host}:{PORT} - is the computer on the backpack's Wi-Fi (SSID YS...)?")


def get(host, name):
    sub, data = request(host, 3, bytes([GET[name], 0]))  # query = empty TLV [tag][0]
    if sub != 0x83 or len(data) < 2 or data[1] != len(data) - 2:  # reply = one TLV with a 1-byte length
        raise RuntimeError(f"the device rejected get {name}: sub {sub:#x}, data [{data.hex(' ')}]")
    return data[0], data[2:]


def set_(host, tlv, sno=SNO, ok=(0,)):
    """ok = codes treated as success, e.g. (0, 7) for play all (7: already playing all, nothing to resume)."""
    sub, data = request(host, 2, tlv, sno)
    code = data[0] if data else 255  # ack: first byte 0 = ok, otherwise an error code
    if sub not in (0x82, 0x84) or code not in ok:
        raise RuntimeError(f"the device rejected the command: sub {sub:#x}, errcode {code} ({ERR.get(code, '?')})")


def pack(nodes, limit=MAX_MERGED):
    """Merge consecutive nodes into frames of up to limit B. The backpack accepts several nodes per frame (the
    Android app sends small programs that way); headers + the first image chunk in one frame save 2 acknowledgements."""
    out = []
    for n in nodes:
        if out and len(out[-1]) + len(n) <= limit:
            out[-1] += n
        else:
            out.append(n)
    return out


def send(host, nodes, timeout=2.0, tries=3):
    """Send the nodes of one operation (e.g. a program), merged by pack(), with sno ...0001, ...0002 like the iOS
    app. The first frame (headers) goes alone, then up to WINDOW frames in flight; a frame without an acknowledgement
    after timeout s is sent again, up to tries times."""
    # shortcut: a lost chunk arrives after the next one; the backpack assembles chunks by number, order not tested
    base, pkts = SNO >> 16 << 16, []
    for i, tlv in enumerate(pack(nodes), 1):
        pkts.append(frame(2, tlv, base | i))
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.bind(("", LOCAL_PORT))
        pend, nxt = {}, 0  # sno -> [reply deadline, tries]
        while nxt < len(pkts) or pend:
            while nxt < len(pkts) and len(pend) < (1 if nxt < 2 else WINDOW):
                s.sendto(pkts[nxt], (host, PORT))
                nxt += 1
                pend[base | nxt] = [time.monotonic() + timeout, 1]
            sno = min(pend, key=lambda k: pend[k][0])
            s.settimeout(max(0.001, pend[sno][0] - time.monotonic()))
            try:
                rsno, rsub, rdata = unframe(s.recvfrom(1024)[0])
            except socket.timeout:
                if pend[sno][1] >= tries:
                    raise TimeoutError(f"no answer from {host}:{PORT} - is the computer on the backpack's Wi-Fi?")
                s.sendto(pkts[(sno & 0xFFFF) - 1], (host, PORT))
                pend[sno] = [time.monotonic() + timeout, pend[sno][1] + 1]
                continue
            if rsno in pend and rsub in (0x82, 0x84):  # skip late replies to earlier frames
                if not rdata or rdata[0]:
                    code = rdata[0] if rdata else 255
                    raise RuntimeError(f"the device rejected frame {rsno & 0xFFFF}: sub {rsub:#x}, "
                                       f"errcode {code} ({ERR.get(code, '?')})")
                del pend[rsno]


def raw_rgb(d, w, h):
    """PPM P6 (8-bit) or uncompressed 24/32-bit BMP of exactly w x h -> w*h*3 B (R, G, B, rows from the top).
    Anything else -> None."""
    if d[:2] == b"P6":
        m = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", d)
        if m and (int(m[1]), int(m[2])) == (w, h) and len(d) >= m.end() + w * h * 3:
            return d[m.end():m.end() + w * h * 3]
    elif d[:2] == b"BM" and len(d) >= 34:
        off = struct.unpack_from("<I", d, 10)[0]
        bw, bh, _, bpp, comp = struct.unpack_from("<iiHHI", d, 18)
        stride, n = (bw * bpp + 31) // 32 * 4, bpp // 8
        if (bw, abs(bh)) == (w, h) and bpp in (24, 32) and comp == 0 and len(d) >= off + stride * h:
            rows = range(h) if bh < 0 else range(h - 1, -1, -1)  # bh < 0: rows stored from the top
            return b"".join(bytes(d[off + y * stride + x * n + c] for c in (2, 1, 0)) for y in rows for x in range(w))
    return None


def pil_frames(path, w, h):
    """Pillow: every animation frame scaled to fit inside w x h (aspect kept, black bars, transparency -> black)."""
    from PIL import Image, ImageOps, ImageSequence
    out = []
    with Image.open(path) as im:
        anim = getattr(im, "n_frames", 1) > 1
        for fr in ImageSequence.Iterator(im):
            delay = fr.info.get("duration") if anim else None  # read before the next seek
            fr = (fr if anim else ImageOps.exif_transpose(fr)).convert("RGBA")  # phone photos: EXIF rotation
            s = min(w / fr.width, h / fr.height)
            size = (max(1, round(fr.width * s)), max(1, round(fr.height * s)))
            canvas = Image.new("RGBA", (w, h), (0, 0, 0, 255))
            # upscaling with NEAREST keeps pixel art sharp; LANCZOS for photos
            canvas.alpha_composite(fr.resize(size, Image.NEAREST if s >= 1 else Image.LANCZOS),
                                   ((w - size[0]) // 2, (h - size[1]) // 2))
            out.append((canvas.convert("RGB").tobytes(), delay))
    return out


def sips_rgb(path, w, h):
    """macOS without Pillow: sips scales the image to fit inside w x h and pads it with black (first frame only)."""
    info = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path],
                          check=True, capture_output=True, text=True).stdout
    iw, ih = (int(re.search(k + r": (\d+)", info)[1]) for k in ("pixelWidth", "pixelHeight"))
    s = min(w / iw, h / ih)
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "frame.bmp")
        subprocess.run(["sips", "-s", "format", "bmp", "-z", str(max(1, round(ih * s))), str(max(1, round(iw * s))),
                        path, "--out", out], check=True, capture_output=True)
        subprocess.run(["sips", "-p", str(h), str(w), "--padColor", "000000", out], check=True, capture_output=True)
        with open(out, "rb") as fh:
            return raw_rgb(fh.read(), w, h)


def load_frames(path, w=W, h=H):
    """Image file -> [(w*h*3 B of RGB, delay in ms or None)], one entry per animation frame.
    Exact-size PPM/BMP: read directly. Otherwise Pillow if installed (any format and size, all animation frames
    with their delays), else sips on macOS (first frame only)."""
    with open(path, "rb") as fh:
        rgb = raw_rgb(fh.read(), w, h)
    if rgb is not None:
        return [(rgb, None)]
    try:
        return pil_frames(path, w, h)
    except ImportError:
        pass
    if shutil.which("sips"):
        rgb = sips_rgb(path, w, h)
        if rgb is not None:
            return [(rgb, None)]
    raise ValueError(f"{path}: without Pillow only PPM (P6) or 24/32-bit BMP of exactly {w}x{h} is supported "
                     "(install Pillow: python3 -m pip install pillow)")


def load_rgb(path, w=W, h=H):
    """Image file -> w*h*3 B (R, G, B, rows from the top) of the first animation frame; see load_frames()."""
    return load_frames(path, w, h)[0][0]


def planes(rgb, bits=5, w=W, h=H):
    """RGB -> bit planes like garphic_matrix in the app: bits 7..3 x (R, G, B), each h*w/8 B, rows from the top,
    pixel x = bit (x % 8) of byte x // 8. The panel is linear (docs/explanation/display-and-color.md): gamma is
    applied separately."""
    out = bytearray()
    for b in range(7, 7 - bits, -1):
        for c in range(3):
            for y in range(h):
                for x0 in range(0, w, 8):
                    out.append(sum((rgb[(y * w + x0 + i) * 3 + c] >> b & 1) << i for i in range(min(8, w - x0))))
    return bytes(out)


def tlv_len(n):  # length of a resource TLV: 1 B up to 0x7f, then 81 xx or 82 lo hi
    return bytes([n]) if n < 0x80 else bytes([0x81, n]) if n < 0x100 else bytes([0x82, n & 255, n >> 8])


def selector(pgm, rect=0, item=0, save=True):
    """Start of every item node: 09 save (1 = to flash, 0 = show only), 0c program, 0d region, 0e item.
    save=False for a whole program: the new content lives only in RAM, and the earlier saved version of that slot
    is gone (after power-off the slot is empty, docs/explanation/device-memory.md); the live window (region 1)
    does not do this."""
    return bytes([9, 1, int(save), 0x0C, 1, pgm, 0x0D, 1, rect, 0x0E, 1, item])


def chunks(data, sel, res_type=0):
    """Resource in chunks of 1024 B: 12 [chunk count, number, 1024, type] 13 [data]; type 0 = program, 3 = play_list."""
    n = -(-len(data) // 1024)
    return [sel + struct.pack("<BBHHHB", 0x12, 7, n, i, 1024, res_type) + b"\x13" + tlv_len(len(part)) + part
            for i, part in ((i, data[i * 1024:(i + 1) * 1024]) for i in range(n))]


def effect(model=1, speed=10, stay=3, border=0):
    """14: entry effect (ANIM), speed (the app: 10), dwell time [s]; 15: border (0 = none)."""
    out = bytes([0x14, 3, model, speed - 1, stay])
    if border >= 16:
        return out + bytes.fromhex("1512 09 0508040301081c3e7f") + bytes(8)
    if border >= 10:  # segments; 10-12 kind 0, 13-15 kind 1; colors red / green / yellow
        n = (border - 9) % 3
        return out + bytes([0x15, 5, 9, border > 12, 0 if n == 2 else 255, 0 if n == 1 else 255, 0])
    return out + (bytes([0x15, 9, 9, BORDER[border][0], 8, 1, 3, 1, *BORDER[border][1:]]) if border else b"")


def text_item(text, sel, size=16, color=(255, 0, 0), bg=(0, 0, 0), align=(1, 1), w=W, h=H, raw=None, **fx):
    """Text drawn by the backpack with its built-in font. size 12/16/24/32 or 0 = auto; align (horizontal,
    vertical): 0 left/top, 1 center, 2 right/bottom; raw = ready-made bytes (clock tokens). Wraps by character."""
    data = bytes([3, 1, align[0], 3, 0, align[1], 0, *color, *bg]) + (raw if raw is not None else text.encode("gb2312"))
    prop = bytes([0x11, 10, 0, 1, 0, 6, 1, 0, size, 0]) + struct.pack("<H", h if fx.get("model") == 4 else w)
    return [sel + effect(**fx) + prop] + chunks(data, sel)


def image_item(pages, sel, w=W, h=H, delays=None, bits=5, **fx):
    """An image or several pages (they change every stay s with the effect), or a GIF: delays = time of each
    animation frame [ms]. bits: planes per color; the backpack accepts up to 8 but shows only the top 5."""
    data = b"".join(planes(pg, bits, w, h) for pg in pages)
    if delays:  # item type 08: animation frame times LE16 at the start of the data; dwell 0 like the app
        prop = bytes([0x11, 12, 0, 1, 0, 8, 3, bits]) + struct.pack("<HHH", len(pages), w, h)
        data, fx = b"".join(struct.pack("<H", d) for d in delays) + data, dict(fx, stay=0)
    else:  # [control 00 01 00] type 07, colors 3, bits, pages, no delay, w, h, length of the last page
        prop = bytes([0x11, 16, 0, 1, 0, 7, 3, bits]) + struct.pack("<HHHHH", len(pages), 0xFFFF, w, h,
                                                                    h if fx.get("model") == 4 else w)
    return [sel + effect(**fx) + prop] + chunks(data, sel)


def region(k, rect, bg=0):  # 0d region k, 1d: x y w h (LE16) and a background byte
    return bytes([0x0D, 1, k, 0x1D, 9]) + struct.pack("<HHHH", *rect) + bytes([bg])


def program(items, pgm=0, regions=((0, 0, W, H),), type_bg=0, loops=1, seconds=None):
    """Program = header (08 number, 1c play mode, regions 0d/1d) + item nodes (items: lists of nodes; format in
    docs/reference/program-format.md). loops = how many times to play the items; seconds = play that many seconds
    instead. type_bg 3/4: region 1 is the background under the text of region 0; 1: the image shows only inside the
    letters. Returns the nodes; send()/pack() merge them into frames."""
    node = bytes([8, 2, 0, pgm, 9, 1, 1, 0x0C, 1, pgm, 0x1C, 6, type_bg, seconds is not None]) + \
        struct.pack("<HH", loops if seconds is None else seconds, 3)  # 3 = time_sync like the apps
    node += b"".join(region(k, r, type_bg if k else 0) for k, r in enumerate(regions))
    return [node] + [n for it in items for n in it]


def image_frames(rgb):
    """Image nodes as program 0 - byte for byte like the frames of the iOS app (type_bg 3)."""
    return program([image_item([rgb], selector(0))], type_bg=3)


def pairs(secs, idx):  # like add_play_list in the app library: segments of <= 255 s, after a final 255 a pair (0, idx)
    out = bytearray()
    while True:
        d = min(secs, 255)
        out += bytes([d, idx])
        secs -= d
        if secs <= 0:
            return out + (bytes([0, idx]) if d == 255 else b"")


def play_list(order, start=0):
    """Daily schedule (res_type 3, no program selector): order = [(program number 1.., seconds)] repeated through
    the whole day of the backpack clock; the first entry starts at start (s after 00:00). Data: LE16 pair count,
    pairs (time s, number - 1); up to 18000 pairs (library buffer), total 86400 s. Returns the chunk nodes."""
    cyc, data, k = sum(s for _, s in order), bytearray(), 0
    t = start % cyc - cyc  # start of the cycle that contains 00:00
    while t < 86400:
        pgm, secs = order[k % len(order)]
        if min(t + secs, 86400) > max(t, 0):
            data += pairs(min(t + secs, 86400) - max(t, 0), pgm - 1)
        t, k = t + secs, k + 1
    if len(data) // 2 > 18000:
        raise ValueError(f"the schedule has {len(data) // 2} segments; the maximum is 18000 (average >= 5 s)")
    return chunks(struct.pack("<H", len(data) // 2) + data, b"", 3)


def play(pgm, seconds=None, loops=None):
    """18 06 02 number 00 PT N: PT 01 = N seconds, 00 = N loops of the content; then the normal change from the next
    program (docs/explanation/device-memory.md). Without a time: 32767 s (~9 h) like the app, in practice permanent."""
    pt, n = (0, loops) if loops else (1, seconds or 0x7FFF)
    return bytes([0x18, 6, 2, pgm, 0, pt]) + struct.pack("<H", n)


def text_part(item, pgm=0):
    """text_part_update: the nodes of a text item (text_item) with 19 04 02 p r i in front, no program header.
    Replaces item 1 of region 1 (text or image) in ~0.3 s, without blanking, permanently
    (docs/explanation/device-memory.md)."""
    return [bytes([0x19, 4, 2, pgm, 0, 0]) + item[0]] + item[1:]


def live_frames(rgb, rect=(0, 0, W, H), bits=5):
    """rt_show to region 1: an image at once, not saved (09 = 0), in the window rect over program 1. Region 1 does
    not go dark while sending (region 0 does). The window stays until live_off() or until a program is saved; it
    disappears at power-off, and program 1 stays."""
    sel = selector(0, 1, save=False)
    item = image_item([rgb], sel, rect[2], rect[3], bits=bits)
    return [sel[:6] + region(1, rect), bytes.fromhex("190402000100") + item[0]] + item[1:]


def live_off():  # the 0x0 window disappears (play all and power off/on do not remove it); play redraws the freed area
    return [selector(0, 1, save=False)[:6] + region(1, (0, 0, 0, 0))]


def clock_bytes(fmt):
    """"{hh}:{mm}" -> text with 06 digits field tokens that the backpack replaces with live time from its clock."""
    tok = {"{YYYY}": "060400", "{YY}": "060200", "{MM}": "060201", "{DD}": "060202",
           "{hh}": "060203", "{mm}": "060204", "{ss}": "060205"}
    parts = re.split("(" + "|".join(re.escape(k) for k in tok) + ")", fmt)
    return b"".join(bytes.fromhex(tok[s]) if s in tok else s.encode("gb2312") for s in parts)


def time_tlv(t):  # 05 09: year LE16, month, day, h, m, s, 0, 0; the clock has no battery - after power-on 2000-01-01
    return bytes([5, 9]) + struct.pack("<H", t.year) + bytes([t.month, t.day, t.hour, t.minute, t.second, 0, 0])


def clock_of(v):  # get clock reply (year LE16, month, day, h, m, s, 0, 0) -> datetime
    return datetime.datetime(struct.unpack("<H", v[:2])[0], *v[2:7])


def show(tag, val):
    if tag == GET["dev_info"]:  # CSV text; fields named like read_param in the app
        f = val.decode("ascii", "replace").split(",", 5)
        f[1:3] = ["_".join(f[1:3])]
        for k, v in zip(("id_dev", "version", "model", "expend", "cid"), f):
            print(f"{k:8} {v}")
    elif tag == GET["clock"] and len(val) >= 7:
        t = clock_of(val)
        print(f"clock    {t} ({(t - datetime.datetime.now()).total_seconds():+.0f} s relative to the computer)")
    elif tag in (TAG_LIGHT, TAG_POWER) and val[:1] == b"\x00" and len(val) == 2:  # 00 level / 00 state
        print(f"bright   {val[1]}" if tag == TAG_LIGHT else f"screen   {'on' if val[1] else 'off'}")
    elif tag == TAG_LIGHT and val and len(val) == 3 * val[0] + 1:  # schedule: n, (brightness, h, m) * n
        print("bright   daily schedule:", ", ".join(f"{v} from {g:02}:{m:02}" for v, g, m in zip(*[iter(val[1:])] * 3)),
              "(light N clears it)")
    elif tag == TAG_POWER and len(val) >= 6:  # timer: n, days (bits, 7f = every day), period h m h m
        # shortcut: only the first period; the app sends one (length 6 is hard-coded in its library)
        # days 1..7 like in the library (bit 0 = day 1; from Sunday or from Monday: not checked)
        days = "" if val[1] == 0x7F else " on days " + ",".join(str(i + 1) for i in range(7) if val[1] >> i & 1)
        print(f"screen   daily timer: on only {val[2]:02}:{val[3]:02}-{val[4]:02}:{val[5]:02}{days}",
              "(power on clears it)")
    else:
        print(f"tag {tag}: {val.hex(' ')}", f"({val.decode()!r})" if val.isascii() and val.decode().isprintable() else "")


def selftest():
    f = frame(3, bytes([GET["dev_info"], 0]))
    # byte for byte like the iOS app 2.5.30 in a capture; the replies below are from the capture too
    assert f == bytes.fromhex("aa55ffff08000100c1030a00d403"), f.hex()
    assert unframe(f) == (SNO, 3, b"\x0a\x00")
    assert unframe(bytes.fromhex("aa55ffff07000100818200 0804")) == (SNO, 0x82, b"\x00")  # ack for set light
    assert unframe(bytes.fromhex("aa55ffff0a00010081830602000418 04"))[1:] == (0x83, b"\x06\x02\x00\x04")  # get light
    assert unframe(bytes.fromhex("aa55ffff07000100818203 0b04"))[1:] == (0x82, b"\x03")  # rejection, errcode 3
    assert unframe(bytes.fromhex("aa55ffff04000200c183"))[1:] == (0x83, b"")  # a header only = "failed"
    for bad in (f[:-1] + b"\x00", b"\x55\xaa" + f[2:], f[:-3]):  # checksum, magic, length
        try:
            unframe(bad)
        except ValueError:
            continue
        raise AssertionError(f"a bad frame got through {bad.hex()}")
    rgb = bytearray(W * H * 3)
    rgb[0], rgb[(1 * W + 9) * 3 + 1] = 255, 128  # R of pixel (0,0) = 255, G of pixel (9,1) = 128
    p = planes(rgb)
    assert len(p) == 7680 and p[0] == 1 and p[512 + 8 + 1] == 2 and sum(p) == 5 + 2, p[:16].hex()
    fr = image_frames(bytes(W * H * 3))
    assert len(fr) == 10  # frames 1, 2 and the header of the last chunk byte for byte like the capture
    assert frame(2, fr[0]) == bytes.fromhex("aa55ffff26000100c102 080200000901010c01001c060300010003000d0100"
                                            "1d09000000004000400000 e604")
    assert frame(2, fr[1], 0xFFFF0002) == bytes.fromhex("aa55ffff29000200c102 0901010c01000d01000e0100140301"
                                                        "0903111000010007030501 00ffff400040004000 3407")
    assert fr[9][:25] == bytes.fromhex("0901010c01000d01000e0100 12070800070000040013820002")
    assert len(pack(fr)) == 8 and pack(fr)[0] == fr[0] + fr[1] + fr[2]  # headers + the first chunk in one frame
    # the text "HELLO" scrolling left, one merged frame - worked example (a) in docs/reference/program-format.md,
    # works on the backpack
    t = pack(program([text_item("HELLO", selector(0), align=(0, 1), model=0)]))
    assert t == [bytes.fromhex("08020000 090101 0c0100 1c06000001000300 0d0100 1d09000000004000400000"
                               "0901010c01000d01000e0100 1403000903 110a0001000601001000 4000"
                               "0901010c01000d01000e0100 1207010000000004 00 1312 030100030001 00ff0000000000 48454c4c4f")]
    gif = image_item([bytes(W * H * 3)] * 2, selector(0), delays=[100, 100])  # 4 B of times + 2 x 7680 -> 16 chunks
    assert gif[0][12:] == bytes.fromhex("1403010900 110c 000100 08 03 05 0200 4000 4000") and len(gif) == 17
    assert gif[1][21:29] == bytes.fromhex("13820004 64006400")  # the first chunk starts with the 100 ms times
    assert effect(border=7)[5:] == bytes.fromhex("1509 09 03 08 01 03 01 ff0000")
    assert effect(border=10)[5:] == bytes.fromhex("1505 09 00 ff0000") and len(effect(border=16)) == 25
    assert clock_bytes("{hh}:{mm}") == bytes.fromhex("0602033a060204")
    assert time_tlv(datetime.datetime(2026, 12, 9, 23, 13, 20)) == bytes.fromhex("0509ea070c09170d140000")
    assert clock_of(bytes.fromhex("d007 0101 000429 0000")) == datetime.datetime(2000, 1, 1, 0, 4, 41)  # after start
    assert (GAMMA[0], GAMMA[64], GAMMA[128], GAMMA[255]) == (0, 27, 84, 254)
    lv = live_frames(bytes(W * H * 3))  # live window, verified on the device
    assert lv[0] == bytes.fromhex("090100 0c0100 0d0101 1d09000000004000400000") and lv[1][:23] == bytes.fromhex(
        "190402000100 090100 0c0100 0d0101 0e0100 1403010903") and len(pack(lv)) == 8
    small = pack(live_frames(bytes(16 * 16 * 3), (24, 24, 16, 16), bits=3))  # 288 B of data: all in 1 frame
    assert len(small) == 1 and small[0][9:19] == bytes.fromhex("1d09 1800 1800 1000 1000") and len(planes(
        bytes(16 * 16 * 3), 3, 16, 16)) == 288 and bytes.fromhex("070303 0100 ffff 1000 1000 1000") in small[0]
    assert pairs(255, 0) == bytes([255, 0, 0, 0]) and pairs(256, 0) == bytes([255, 0, 1, 0])  # like add_play_list
    one = play_list([(2, 86400)])  # a whole day of program 2: 338 x 255 s + 210 s (verified on the device)
    assert len(one) == 1 and one[0][:13] == bytes.fromhex("1207 0100 0000 0004 03 13 82a802") and one[0][13:17] == \
        bytes.fromhex("5301 ff01") and one[0][-2:] == bytes([210, 1])
    rev = play_list([(3, 6), (2, 6), (1, 6)])  # cycle 3, 2, 1 of 6 s each: 14400 pairs, 29 chunks (verified)
    assert len(rev) == 29 and rev[0][:17] == bytes.fromhex("1207 1d00 0000 0004 03 13 820004 4038 0602")
    assert play_list([(1, 10), (2, 5)], 7)[0][13:21] == bytes.fromhex("012d 0200 0501 0a00")  # P1 from 7 s:
    # 11521 pairs: 0-2 s P1, 2-7 P2, from 7 s P1 (10 s), P2 (5 s) ... until 86400
    assert play(1, 5) == bytes.fromhex("180602010001 0500") and play(2, loops=1) == bytes.fromhex("180602020000 0100")
    assert play(1) == bytes.fromhex("1806020100 01ff7f")  # like the app: permanent (32767 s)
    tp = text_part(text_item("■", selector(1), color=(0, 255, 0)), 1)  # verified on the device
    assert tp[0][:18] == bytes.fromhex("190402010000 090101 0c0101 0d0100 0e0100") and len(tp) == 2
    assert live_off() == [bytes.fromhex("090100 0c0100 0d0101 1d09 0000000000000000 00")]
    assert pack([b"a" * 600, b"b" * 500, b"c" * 100]) == [b"a" * 600 + b"b" * 500, b"c" * 100]
    # send(): a fake device on 127.0.0.1 acknowledges the frames, the third is lost once -> resend, 2 frames in flight
    got, srv = [], socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    srv.bind(("127.0.0.1", PORT))
    srv.settimeout(3)

    def fake():
        while len(got) < 6:
            pkt, addr = srv.recvfrom(2048)
            sno = unframe(pkt)[0]
            if sno & 0xFFFF == 3 and 0 not in got:
                got.append(0)  # marker: lost
                continue
            got.append(sno & 0xFFFF)
            srv.sendto(frame(0x82, b"\x00", sno), addr)
    th = threading.Thread(target=fake, daemon=True)
    th.start()
    send("127.0.0.1", [bytes([i]) * 700 for i in range(5)], timeout=0.3)  # 700 B: pack does not merge
    th.join()
    srv.close()
    assert got == [1, 2, 0, 4, 5, 3], got  # 1 alone, then 2 in flight; 3 lost (0), resent after the timeout
    print("selftest ok")


def rgb_arg(s):
    if not re.fullmatch(r"[0-9a-fA-F]{6}", s):
        raise argparse.ArgumentTypeError("color as RRGGBB, e.g. ff0000")
    return tuple(bytes.fromhex(s))


def wifi_rejoin():
    """macOS: after the backpack restarts, the Mac does not always rejoin its network by itself (once it took > 5
    min). Switching Wi-Fi off and on joins the remembered network in ~2 s. True = the Mac is on the backpack's
    network again."""
    if sys.platform != "darwin":  # shortcut: no automatic rejoin on Linux (nmcli not tested), join by hand
        return False
    m = re.search(r"Hardware Port: Wi-Fi\nDevice: (\w+)",
                  subprocess.run(["networksetup", "-listallhardwareports"], capture_output=True, text=True).stdout)
    dev = m[1] if m else "en0"

    def addr():
        return subprocess.run(["ipconfig", "getifaddr", dev], capture_output=True, text=True).stdout.strip()

    def joined():
        return addr().startswith("192.168.43.")
    if joined():
        return False  # the Mac is on the backpack's network: the backpack is off or still starting
    if addr():  # another network: switching Wi-Fi would only drop it, and macOS would likely rejoin it anyway
        print(f"the backpack does not answer and this Mac is on another network ({addr()}): "
              "join the backpack's Wi-Fi (YS...) and try again", file=sys.stderr)
        return False
    print(f"the backpack does not answer and the Mac is not on its network: switching Wi-Fi off and on ({dev})",
          file=sys.stderr)
    for state in ("off", "on"):
        subprocess.run(["networksetup", "-setairportpower", dev, state], check=True)
        time.sleep(2)
    for _ in range(15):
        if joined():
            return True
        time.sleep(1)
    # macOS picks the network itself: if another remembered network (e.g. at home) is in range, it may join that
    ip = subprocess.run(["ipconfig", "getifaddr", dev], capture_output=True, text=True).stdout.strip()
    print(f"the Mac is on another network ({ip or 'no address'}): choose the backpack network YS... by hand in the "
          "Wi-Fi menu", file=sys.stderr)
    return False


def run(a):
    h = a.host
    if a.cmd in ("info", "get"):
        for name in ("dev_info", "clock", "light", "power") if a.cmd == "info" else (a.name,):
            show(*get(h, name))
        return
    if a.cmd not in ("live", "play"):  # clock: restarts at 2000-01-01 and runs 0.1% slow; live and play must be fast
        set_(h, time_tlv(datetime.datetime.now() + datetime.timedelta(seconds=0.5)))  # +0.5 s = rounding
    if a.cmd in ("image", "text", "clock"):
        fxs, sel = dict(model=a.anim, speed=a.speed, stay=a.stay, border=a.border), selector(a.pgm - 1)
        dur = dict(loops=a.loops, seconds=a.seconds)  # 1c: how many times to play the content or for how many seconds
    if a.cmd == "light":
        if get(h, "light")[1] != bytes([0, a.level]):  # write to flash only on change; a schedule is overwritten too
            set_(h, bytes([TAG_LIGHT, 2, 0, a.level]))  # [tag][2][type 0 = constant brightness][value_fix]
    elif a.cmd == "power":
        set_(h, bytes([TAG_POWER, 2, 0, a.state == "on"]))  # [tag][2][0][type 1 = on, 0 = off]
    elif a.cmd == "image":  # a.frames: loaded and checked in main() before anything is sent
        pages = [rgb if a.raw else rgb.translate(GAMMA) for rgb, _ in a.frames]
        send(h, program([image_item(pages, sel, delays=a.delays, **fxs)], a.pgm - 1, type_bg=3, **dur))
    elif a.cmd == "text":
        al = ("left", "center", "right").index(a.align)
        item = text_item(a.text, sel, a.size, a.color, a.bg, (al, 1), **fxs)
        send(h, text_part(item, a.pgm - 1) if a.update else program([item], a.pgm - 1, **dur))
    elif a.cmd == "clock":
        send(h, program([text_item("", sel, a.size, a.color, raw=clock_bytes(a.format), **fxs)], a.pgm - 1, **dur))
    elif a.cmd == "live":
        if a.off:  # without play all the freed area stays black (idscreen off and power on do not help)
            send(h, live_off())
            set_(h, PLAY_ALL, ok=(0, 7))
        else:
            send(h, live_frames(a.frames[0][0].translate(GAMMA), a.rect, a.bits))
    elif a.cmd == "play":  # 18 03 00 00 ff = all in turn, 18 03 01 00 ff = next; a number: play()
        if a.which == "all":
            set_(h, PLAY_ALL, ok=(0, 7))
        elif a.which == "next":
            set_(h, NEXT)
        else:
            set_(h, play(int(a.which) - 1, a.seconds, a.loops))
    elif a.cmd == "order":  # the schedule starts now: the backpack clock was set to the computer time above
        if a.items == ["off"]:
            set_(h, CANCEL_PLAY_LIST)
        else:
            now = datetime.datetime.now()
            t = now.hour * 3600 + now.minute * 60 + now.second + now.microsecond / 1e6
            # shortcut: the backpack takes a schedule at ~0.1 s per chunk + 0.3 s from the start (29 chunks ~2.6 s,
            # 32 chunks ~3.8 s), so the first entry starts with ~1 s accuracy; the clock was set above
            send(h, play_list(a.order, round(t + 0.3 + 0.1 * len(play_list(a.order, int(t))))))
    elif a.cmd == "delete":
        set_(h, bytes([8, len(a.pgm) + 1, 0] + [n - 1 for n in a.pgm]))  # 08 L 00 number-1...: several at once
    elif a.cmd == "idscreen":  # 29 01 1 = firmware version screen, 0 = back to the programs
        set_(h, bytes([0x29, 1, a.state == "on"]))
    elif a.cmd == "blank":  # pgm_flicker: 2d 06 type 0, after how many programs, time in ms LE32; 0 0 turns it off
        set_(h, bytes([0x2D, 6, 0, a.n]) + struct.pack("<I", a.ms))
    elif a.cmd == "clear":
        set_(h, bytes.fromhex("080200ff"))  # {"delete":{"del_all":1}} in build_data_del: program 0xff = all
    print("ok")  # settime: the clock was set above


def main():
    p = argparse.ArgumentParser(description="Host driver for Wi-Fi LED backpacks (UDP, protocol of the LED Space "
                                            "app), factory firmware EXYW-A V2.7.4#V08")
    p.add_argument("--host", default="192.168.43.1",
                   help="backpack IP (default: the address of its hotspot); 255.255.255.255 = broadcast like the app")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("selftest")
    sp.add_parser("info")
    sp.add_parser("get").add_argument("name", choices=GET)
    sp.add_parser("light").add_argument("level", type=int, choices=range(1, 16), metavar="1..15")
    sp.add_parser("power").add_argument("state", choices=("on", "off"))
    fx = argparse.ArgumentParser(add_help=False)
    fx.add_argument("--pgm", type=int, default=1, metavar=f"1..{PGM_MAX}", help="program number")
    fx.add_argument("--anim", type=int, default=1, choices=sorted(ANIM), metavar="N",
                    help="entry effect: " + ", ".join(f"{k} {v}" for k, v in ANIM.items()))
    fx.add_argument("--speed", type=int, default=10, choices=range(1, 256), metavar="1..255",
                    help="effect speed (the app: 10 = ~14 px/s; nonlinear, from ~16-20 the maximum is ~83 px/s)")
    fx.add_argument("--stay", type=int, default=3, choices=range(0, 256), metavar="0..255",
                    help="dwell time / page time [s] (programs change after this time)")
    fx.add_argument("--border", type=int, default=0, choices=range(0, 17), metavar="0..16",
                    help="border: 1-6 running dots, 7-9 blinking (red, green, yellow), 10-15 segments, 16 zigzag")
    fx.add_argument("--loops", type=int, default=1, metavar="N",
                    help="how many times to play the program content before the next one (1..65535, default 1)")
    fx.add_argument("--seconds", type=int, metavar="S", help="instead of --loops: play the program for S seconds "
                    "(1..65535)")
    a = sp.add_parser("image", parents=[fx])
    a.add_argument("paths", nargs="+", help="one or more images; an animated GIF/PNG/WebP gives all its frames "
                   "(Pillow)")
    a.add_argument("--delay", type=int, nargs="+", metavar="MS",
                   help="time of each animation frame in ms, one value per frame over all files; overrides the "
                   "delays of animated files")
    a.add_argument("--raw", action="store_true", help="no gamma 1.6 correction (the app applies it)")
    a = sp.add_parser("text", parents=[fx])
    a.add_argument("text", help="GB2312 characters (ASCII, Chinese); Polish letters only as an image")
    a.add_argument("--size", type=int, default=16, choices=(0, 12, 16, 24, 32),
                   help="0 = auto-fit; 12 looks like 16 (camera)")
    a.add_argument("--color", type=rgb_arg, default=(255, 0, 0), help="RRGGBB")
    a.add_argument("--bg", type=rgb_arg, default=(0, 0, 0), help="RRGGBB background")
    a.add_argument("--align", choices=("left", "center", "right"), default="center")
    a.add_argument("--update", action="store_true", help="replace item 1 of program --pgm with this text (also an "
                   "image): ~0.3 s, no blanking, permanent; --loops/--seconds have no effect")
    a = sp.add_parser("clock", parents=[fx])
    a.add_argument("format", nargs="?", default="{hh}:{mm}", help="tokens {YYYY} {YY} {MM} {DD} {hh} {mm} {ss}")
    a.add_argument("--size", type=int, default=16, choices=(0, 12, 16, 24, 32))
    a.add_argument("--color", type=rgb_arg, default=(0, 255, 0))
    sp.add_parser("settime", help="set the backpack clock to the computer time (every command except "
                                  "info/get/live/play does this too)")
    a = sp.add_parser("live", help="show an image at once, not saved, no blanking, in a window over the programs")
    a.add_argument("path", nargs="?", help="image (without it, only with --off)")
    a.add_argument("--rect", type=int, nargs=4, default=(0, 0, W, H), metavar=("X", "Y", "W", "H"),
                   help="window on the screen, default the whole screen; the image is scaled to W x H; a smaller "
                   "window is faster")
    a.add_argument("--bits", type=int, default=5, choices=range(1, 6), metavar="1..5",
                   help="bits per color: 5 = 32 levels (the backpack shows no more), 1 = 8 colors and ~4x faster")
    a.add_argument("--off", action="store_true", help="remove the live window and return to the programs (play all)")
    a = sp.add_parser("play")
    a.add_argument("which", help="program number, 'all' or 'next'")
    a.add_argument("--seconds", type=int, metavar="S", help="with a number: the program for S s, then the normal "
                   "change (without it: permanent)")
    a.add_argument("--loops", type=int, metavar="K", help="with a number: the program K times, then the normal change")
    a = sp.add_parser("order", help="order and times of programs without re-uploading (schedule); off = end it")
    a.add_argument("items", nargs="+", metavar="N[:S]", help="program numbers in the new order, :S = seconds; "
                   "or off")
    a.add_argument("--seconds", type=int, default=10, metavar="S", help="time of a program without :S (default 10 s)")
    sp.add_parser("delete").add_argument("pgm", type=int, nargs="+", metavar=f"1..{PGM_MAX}")
    sp.add_parser("idscreen").add_argument("state", choices=("on", "off"))
    a = sp.add_parser("blank", help="after every N programs blank the screen for MS ms; 0 0 turns it off")
    a.add_argument("n", type=int, metavar="N")
    a.add_argument("ms", type=int, metavar="MS")
    sp.add_parser("clear").add_argument("--yes", action="store_true", help="confirmation: deleting cannot be undone")
    a = p.parse_args()
    # large ranges are checked here, not through choices: argparse would list every allowed value in the error
    if a.cmd in ("image", "text", "clock", "delete") and not all(1 <= n <= PGM_MAX for n in (
            a.pgm if a.cmd == "delete" else [a.pgm])):
        sys.exit(f"program number: 1..{PGM_MAX}")
    if a.cmd == "clear" and not a.yes:
        sys.exit("clear deletes ALL programs from the backpack memory and cannot be undone - add --yes")
    if a.cmd in ("image", "text", "clock") and not (1 <= a.loops <= 0xFFFF
                                                    and (a.seconds is None or 1 <= a.seconds <= 0xFFFF)):
        sys.exit("--loops and --seconds: 1..65535")
    if a.cmd == "text":
        try:
            a.text.encode("gb2312")
        except UnicodeEncodeError as e:
            sys.exit(f"character {a.text[e.start]!r} does not exist in GB2312 (the backpack font); draw the text as "
                     "an image")
    if a.cmd == "live" and not a.off and (a.path is None or min(a.rect) < 0 or min(a.rect[2:]) < 1
                                          or a.rect[0] + a.rect[2] > W or a.rect[1] + a.rect[3] > H):
        sys.exit(f"live: give an image (or --off); --rect X Y W H must lie inside the screen, size {W}x{H}")
    if a.cmd == "image" or a.cmd == "live" and not a.off:  # images are loaded before anything is sent
        size = (W, H) if a.cmd == "image" else a.rect[2:]
        try:
            a.frames = [f for x in (a.paths if a.cmd == "image" else [a.path]) for f in load_frames(x, *size)]
        except (OSError, ValueError, subprocess.CalledProcessError) as e:
            sys.exit(f"error: {e}")
    if a.cmd == "image":
        n = len(a.frames)
        if a.delay and (len(a.delay) != n or n < 2 or min(a.delay) < 1 or max(a.delay) > 0xFFFF):
            sys.exit(f"--delay: one time of 1..65535 ms for each of the {n} animation frames (at least 2 frames)")
        # without --delay: delays of animated files (10 ms or less = 100 ms, as in web browsers); for still images
        # none, so the pages change every --stay seconds
        anim = n > 1 and any(d is not None for _, d in a.frames)
        a.delays = a.delay or ([min(d, 0xFFFF) if d and d > 10 else 100 for _, d in a.frames] if anim else None)
    if a.cmd == "play" and (a.seconds is not None or a.loops is not None) and (
            not a.which.isdigit() or None not in (a.seconds, a.loops) or not 1 <= (a.seconds or a.loops or 0) <= 0xFFFF):
        sys.exit("play N --seconds S or --loops K: only one of them, 1..65535, only with a program number")
    if a.cmd == "play" and not (a.which in ("all", "next") or a.which.isdigit() and 1 <= int(a.which) <= PGM_MAX):
        sys.exit(f"play: program number 1..{PGM_MAX}, 'all' or 'next'")
    if a.cmd == "order" and a.items != ["off"]:
        try:
            a.order = [(int(n), int(t) if t else a.seconds) for n, _, t in (x.partition(":") for x in a.items)]
        except ValueError:
            a.order = []
        if not a.order or not all(1 <= n <= PGM_MAX and 1 <= t <= 86400 for n, t in a.order):
            sys.exit(f"order: N or N:S (N 1..{PGM_MAX}, S 1..86400 s), or just off")
        try:  # times that are too short give more than 18000 segments per day; checked before anything is sent
            play_list(a.order)
        except ValueError as e:
            sys.exit(f"order: {e}")
    if a.cmd == "blank" and not (0 <= a.n <= 255 and 0 <= a.ms < 2 ** 31 and (a.n == 0) == (a.ms == 0)):
        sys.exit("blank: N 1..255 and MS 1..2147483647 ms, or 0 0 (turn off)")
    if a.cmd == "selftest":
        return selftest()
    try:
        try:
            run(a)
        except OSError as e:  # TimeoutError = no answer; NET_ERRNO = no route to the backpack
            if not ((isinstance(e, TimeoutError) or e.errno in NET_ERRNO) and a.host.startswith("192.168.43.")
                    and wifi_rejoin()):
                raise
            run(a)  # once more, now on the backpack's network
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
