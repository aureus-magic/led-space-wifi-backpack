# Python API reference

This page describes how to use `ledpack.py` as a Python module: constants, functions to talk to the backpack, functions that build content, and image input. The module uses only the standard library. Pillow is optional (see [Command-line reference](command-line.md#image-input)).

## Import the module

From the repository folder, or from any folder that has `ledpack.py` on `sys.path`:

```python
import ledpack
```

After `pip install`, the same `import ledpack` works from anywhere.

Rules that apply to all functions:

- Program numbers in the API are zero-based wire indexes: program 1 is `0`, program 125 is `124`. The command line takes 1-125 and subtracts 1 before it calls these functions. This affects `selector`, `program`, `text_part` and `play`.
- The builders return bytes or lists of bytes (called nodes). They do not send anything. Pass the nodes to `send()`.
- The builders do not apply gamma. For photos, run `rgb.translate(ledpack.GAMMA)` first, as the `image` command does (see [Display and color](../explanation/display-and-color.md)).
- Every function that talks to the backpack binds UDP port 9001 on your computer for the duration of the call. Two programs cannot use it at the same time.
- The driver sets no clock by itself when you call these functions. To set it, call `set_(host, time_tlv(datetime.datetime.now()))` (see [`time_tlv`](#time_tlv)).

## Constants

| Name | Value | Description |
|---|---|---|
| `W`, `H` | 64, 64 | Panel width and height in pixels. |
| `PORT` | 9090 | UDP port of the backpack. |
| `LOCAL_PORT` | 9001 | Local source port. The backpack answers only to this port. |
| `SNO` | `0xFFFF0001` | Default serial number of a single-frame request. |
| `PGM_MAX` | 125 | Highest program number users can use. The backpack has 128 slots, and 126-128 are temporary slots of the official app. |
| `WINDOW` | 2 | Frames in flight in `send()`. With 3 or more, the backpack drops frames. See [Transfer speed](../explanation/transfer-speed.md). |
| `MAX_MERGED` | 1152 | Largest total size in bytes of nodes that `pack()` merges into one frame. |
| `GAMMA` | 256-byte table | Gamma 1.6 table of the official app. Use it with `bytes.translate`. |
| `ANIM` | dict | Entry effect number to description. See the [effect table](command-line.md#entry-effects). |
| `BORDER` | dict | Border number 1-9 to its parameters. Borders 10-16 are computed in `effect()`. |
| `ERR` | dict | Error code to text: 3, 6, 7, 9, 255. See [Error codes](command-line.md#error-codes-from-the-backpack). |
| `GET` | dict | `get` parameter name to tag number. |
| `TAG_POWER`, `TAG_LIGHT` | 4, 6 | Tag numbers of the `power` and `light` parameters. |
| `NET_ERRNO` | set | `errno` values that mean no route to the backpack. They trigger the macOS Wi-Fi rejoin in the command-line tool. |
| `PLAY_ALL`, `NEXT`, `CANCEL_PLAY_LIST` | bytes | Ready-made `set` payloads for `play all`, `play next` and the end of a schedule. |
| `__version__` | `"0.9.0"` | Driver version. |

## Transport functions

The frame format is in [Protocol](protocol.md).

### frame

```python
frame(sub, data, sno=SNO) -> bytes
```

Builds one frame: header, data and checksum.

| Parameter | Description |
|---|---|
| `sub` | Sub-type: 2 = set, 3 = get. |
| `data` | The TLV bytes. |
| `sno` | 32-bit serial number. |

### unframe

```python
unframe(f) -> (sno, sub, data)
```

Decodes a frame from the network. Raises `ValueError` with a full hex dump if the magic, length or checksum is wrong. The checksum is checked only for frames longer than 12 B. A frame that has only a header (10 B) returns empty data.

### request

```python
request(host, sub, data, sno=SNO, timeout=2.0, tries=3) -> (rsub, rdata)
```

Sends one frame and waits for the reply with the same `sno`. Resends after `timeout` seconds, up to `tries` times. Late replies of another kind are ignored. Returns the reply sub-type (`0x82`, `0x83` or `0x84`) and the reply data. Raises `TimeoutError` if the backpack does not answer, and `ValueError` (from `unframe()`) if a reply is corrupt.

### get

```python
get(host, name) -> (tag, value)
```

Reads one parameter. `name` is a key of `GET`. Returns the tag number and the value bytes. Raises `KeyError` for an unknown name and `RuntimeError` if the backpack rejects the query.

```python
>>> ledpack.get("192.168.43.1", "light")
(6, b'\x00\x08')
```

The value `00 08` means constant brightness, level 8.

### set_

```python
set_(host, tlv, sno=SNO, ok=(0,))
```

Sends a `set` command and checks the acknowledgement. `tlv` is the payload (for example `play(0)` or `time_tlv(t)`). `ok` lists the error codes you accept as success; `(0, 7)` suits `PLAY_ALL`. Raises `RuntimeError` for any other code. Returns `None`.

### send

```python
send(host, nodes, timeout=2.0, tries=3)
```

Sends the nodes of one operation, for example a program. It merges them with `pack()`, numbers the frames `0xFFFF0001`, `0xFFFF0002`, and so on, sends the first two frames one at a time, then keeps `WINDOW` frames in flight. A frame without an acknowledgement after `timeout` seconds goes out again, up to `tries` times. Raises `TimeoutError` or `RuntimeError` (the backpack rejected a frame). Returns `None`.

### pack

```python
pack(nodes, limit=MAX_MERGED) -> list[bytes]
```

Merges consecutive nodes into frames of at most `limit` bytes. A node larger than `limit` stays alone. `send()` calls it. Call it yourself to see how many frames a program needs:

```python
frames = ledpack.pack(nodes)
print(len(frames), [len(f) for f in frames])
```

## Content builders

The format of the nodes is in [Program format](program-format.md).

### selector

```python
selector(pgm, rect=0, item=0, save=True) -> bytes
```

Returns the 12-byte start of every item node: save flag, program, region and item.

| Parameter | Description |
|---|---|
| `pgm` | Program index, 0-124. |
| `rect` | Region index. Region 0 is the main one. |
| `item` | Item index in the region. |
| `save` | `True` writes to flash. `False` keeps the content in RAM only. A whole program written with `save=False` also removes the saved version of that slot. |

### chunks

```python
chunks(data, sel, res_type=0) -> list[bytes]
```

Cuts a resource into nodes of up to 1024 bytes of data. `sel` is the selector bytes. `res_type` is 0 for a program and 3 for a schedule.

### effect

```python
effect(model=1, speed=10, stay=3, border=0) -> bytes
```

Builds the effect part of an item: entry effect `model` (a key of `ANIM`), `speed` 1-255, `stay` seconds 0-255 and `border` 0-16.

### text_item

```python
text_item(text, sel, size=16, color=(255, 0, 0), bg=(0, 0, 0), align=(1, 1), w=W, h=H, raw=None, **fx) -> list[bytes]
```

Builds a text item that the backpack draws with its built-in font.

| Parameter | Description |
|---|---|
| `text` | A string that encodes to GB2312. Raises `UnicodeEncodeError` for other characters. |
| `sel` | Result of `selector()`. It sets the program, region and item. |
| `size` | 12, 16, 24, 32, or 0 to fit automatically. |
| `color`, `bg` | Tuples `(R, G, B)` of 0-255. |
| `align` | `(horizontal, vertical)`. 0 = left or top, 1 = center, 2 = right or bottom. |
| `w`, `h` | Size of the region that holds the item. Use the region size. |
| `raw` | Ready-made text bytes (clock tokens from `clock_bytes()`). Replaces `text`. |
| `**fx` | `model`, `speed`, `stay`, `border` for `effect()`. |

Returns a list of nodes: the item header, then the data chunks.

### image_item

```python
image_item(pages, sel, w=W, h=H, delays=None, bits=5, **fx) -> list[bytes]
```

Builds an image item.

| Parameter | Description |
|---|---|
| `pages` | List of RGB byte strings of `w * h * 3` bytes. One page is a still image. Several pages change every `stay` seconds with the effect. |
| `sel` | Result of `selector()`. |
| `w`, `h` | Image size. It must match the region. |
| `delays` | List of times in ms, one per page. If you give it, the item is an animation and `stay` is set to 0. |
| `bits` | Bit planes per color, 1-8. The backpack shows only the top 5. |
| `**fx` | `model`, `speed`, `stay`, `border` for `effect()`. |

### region

```python
region(k, rect, bg=0) -> bytes
```

Builds the node bytes for region `k` with `rect = (x, y, w, h)`. `bg` is the background byte. `program()` calls it for you.

### program

```python
program(items, pgm=0, regions=((0, 0, W, H),), type_bg=0, loops=1, seconds=None) -> list[bytes]
```

Builds all nodes of a program.

| Parameter | Description |
|---|---|
| `items` | List of results of `text_item()` and `image_item()`. Each item's selector decides its region. |
| `pgm` | Program index, 0-124. It must equal the `pgm` of the selectors. |
| `regions` | Tuple of `(x, y, w, h)`, one per region, in region order. |
| `type_bg` | 0 = later regions cover earlier ones. 1 = the image of region 1 shows only inside the letters of region 0. 3 or 4 = region 1 is a background under the text of region 0. The value also goes into the `bg` byte of regions after the first. 3 is what the `image` command uses. |
| `loops` | How many times the program plays its items. |
| `seconds` | Play for this many seconds instead of `loops`. |

Returns the list of nodes. Pass it to `send()`.

### live_frames

```python
live_frames(rgb, rect=(0, 0, W, H), bits=5) -> list[bytes]
```

Builds nodes that show `rgb` at once in region 1, which is a window `rect = (x, y, w, h)` over program 1. `rgb` must have `rect[2] * rect[3] * 3` bytes. The window is not saved and does not blank. See [Update the screen live](../how-to/update-the-screen-live.md).

### live_off

```python
live_off() -> list[bytes]
```

Builds the nodes that shrink the window to 0 × 0. Follow it with `set_(host, PLAY_ALL, ok=(0, 7))`, or the freed area stays black.

### play

```python
play(pgm, seconds=None, loops=None) -> bytes
```

Builds the `set` payload that plays only program `pgm` (index 0-124). With `seconds` or `loops`, the program plays that long and then the normal change continues from the next program. Without both, it plays about 9 hours (32767 s), in practice permanently. The effect is RAM only. Send it with `set_()`.

### play_list

```python
play_list(order, start=0) -> list[bytes]
```

Builds the nodes of a daily schedule. `order` is a list of `(program number 1-125, seconds)`. This function takes program numbers, not indexes. `start` is the second after 00:00 at which the first entry starts. Raises `ValueError` if the day needs more than 18000 segments. Send with `send()`.

### text_part

```python
text_part(item, pgm=0) -> list[bytes]
```

Wraps the nodes of `text_item()` so that they replace item 1 of an existing program in place, in about 0.3 s without blanking. `item` is the result of `text_item(..., selector(pgm), ...)`, with the same `pgm`. `pgm` is the program index.

### clock_bytes

```python
clock_bytes(fmt) -> bytes
```

Turns a format such as `"{hh}:{mm}"` into text bytes with clock tokens. Tokens are `{YYYY}`, `{YY}`, `{MM}`, `{DD}`, `{hh}`, `{mm}` and `{ss}`. Pass the result as `raw=` to `text_item()`.

### time_tlv

```python
time_tlv(t) -> bytes
```

Builds the payload that sets the backpack clock to the `datetime.datetime` `t`.

```python
import datetime
ledpack.set_(host, ledpack.time_tlv(datetime.datetime.now()))
```

### planes

```python
planes(rgb, bits=5, w=W, h=H) -> bytes
```

Converts `w * h * 3` bytes of RGB into bit planes: the top `bits` bits of R, G and B, each plane `h * w / 8` bytes. `image_item()` calls it.

## Image input

### raw_rgb

```python
raw_rgb(d, w, h) -> bytes | None
```

Reads a binary PPM (P6, 8-bit) or an uncompressed 24-bit or 32-bit BMP of exactly `w` × `h` from the bytes `d`. Returns `w * h * 3` bytes (R, G, B, rows from the top), or `None` for anything else.

### load_frames

```python
load_frames(path, w=W, h=H) -> list[(bytes, int | None)]
```

Loads an image file. Returns one `(rgb, delay_ms)` per animation frame. `delay_ms` is `None` for still images. Exact-size PPM and BMP files are read directly. With Pillow, any format and size works: the image is scaled to fit inside `w` × `h` with the aspect ratio kept, the rest is black, and transparency becomes black. Without Pillow on macOS, `sips` converts the first frame. Raises `ValueError` when no method works, `OSError` when the file cannot be read, and `subprocess.CalledProcessError` when `sips` fails.

### load_rgb

```python
load_rgb(path, w=W, h=H) -> bytes
```

Returns the RGB bytes of the first animation frame of `load_frames()`.

## Examples

The three examples use only functions of the module. Replace `HOST` with `"192.168.43.1"`, or your backpack's address. The computer must be on the backpack's Wi-Fi network.

Status: the frames of each example were built offline and checked for sizes and header bytes. They were not sent when this page was written. The program structure comes from the official app's encoder (From the app). The tested screen layouts are named under each example.

### Text on top of a background image

One program with two full-screen regions. Region 0 holds the text. Region 1 holds the image. `type_bg=3` puts the image behind the text.

```python
import ledpack as lp

HOST = "192.168.43.1"
rgb = lp.load_rgb("photo.jpg").translate(lp.GAMMA)    # 64 x 64 RGB, gamma applied

nodes = lp.program(
    [
        lp.text_item("HELLO", lp.selector(0, 0, 0), color=(255, 255, 0)),   # region 0, item 0
        lp.image_item([rgb], lp.selector(0, 1, 0)),                         # region 1, item 0
    ],
    pgm=0,                                    # program 1
    regions=((0, 0, lp.W, lp.H), (0, 0, lp.W, lp.H)),
    type_bg=3,
)
lp.send(HOST, nodes)
```

Offline check: `lp.pack(nodes)` gives 9 frames (sizes 151 B, seven of 1049 B, then 537 B). The first frame starts with `08 02 00 00 09 01 01 0c 01 00 1c 06 03 00 01 00 03 00`, so `type_bg` is 3 and the program plays once. Both `0d`/`1d` region entries follow.

Status: the encoding of two regions and `type_bg` matches the official app's encoder (From the app). Text on a background image with `type_bg` 3 and 4 was tested on the device with two full-screen regions (Verified). The exact call above, with a black text background, was not sent (Inferred).

### Split screen: text above, image below

Region 0 is the top half (64 × 32). Region 1 is the bottom half. `type_bg` stays 0.

```python
import ledpack as lp

HOST = "192.168.43.1"
w, h = lp.W, lp.H // 2                           # 64 x 32 per region
bottom = lp.load_rgb("icon.png", w, h).translate(lp.GAMMA)   # scaled to fit 64 x 32

nodes = lp.program(
    [
        lp.text_item("HI", lp.selector(0, 0, 0), w=w, h=h, color=(0, 255, 0)),
        lp.image_item([bottom], lp.selector(0, 1, 0), w, h),
    ],
    pgm=0,
    regions=((0, 0, w, h), (0, h, w, h)),         # top half, bottom half
)
lp.send(HOST, nodes)
```

Offline check: `lp.pack(nodes)` gives 5 frames (sizes 148, 1049, 1049, 1049, 793 B). The first frame has the regions `0d 01 00 1d 09 00 00 00 00 40 00 20 00 00` and `0d 01 01 1d 09 00 00 20 00 40 00 20 00 00`. Program format describes this layout under [Regions and type_bg](program-format.md#regions-and-type_bg).

Status: a 64 × 32 text region above a 64 × 32 image region was tested on the device (Verified).

### Upload three pictures once and switch quickly

Save three pictures as programs 1-3. Then `play` switches between them in RAM only, without writing to flash. The picture changes about 30-90 ms after the command.

```python
import time
import ledpack as lp

HOST = "192.168.43.1"
files = ["a.png", "b.png", "c.png"]

for n, path in enumerate(files, 1):               # program numbers 1, 2, 3
    rgb = lp.load_rgb(path).translate(lp.GAMMA)
    nodes = lp.program([lp.image_item([rgb], lp.selector(n - 1))], n - 1, type_bg=3)
    lp.send(HOST, nodes)                          # saved to flash; slow, do it once

for n in (1, 2, 3, 2, 1):                         # fast part
    lp.set_(HOST, lp.play(n - 1))                 # play() takes the index, so n - 1
    time.sleep(0.5)

lp.set_(HOST, lp.PLAY_ALL, ok=(0, 7))             # back to the normal cycle
```

Offline check: each of the three programs packs to 8 frames (1116, six of 1049, and 537 B). The first bytes of program 2 are `08 02 00 01 09 01 01 0c 01 01 ...`. `play(2)` returns `18 06 02 02 00 01 ff 7f`, program 3 for 32767 s.

Status: switching with `play N` was measured on the device (Verified). `play` is lost at power-off. See [Device memory](../explanation/device-memory.md).

## See also

- [Command-line reference](command-line.md)
- [Program format](program-format.md)
- [Protocol](protocol.md)
- [Show images and animations](../how-to/show-images-and-animations.md)
- [Transfer speed](../explanation/transfer-speed.md)
