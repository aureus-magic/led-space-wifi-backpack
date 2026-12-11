# Program format reference

This page describes how content is encoded for the backpack: programs, regions, items, animations, text, bit-plane images, the live window, the schedule, and worked byte examples. The frame and command layer is on [Protocol](protocol.md).

Status labels:

| Label | Meaning |
|---|---|
| Verified | Tested on the reference unit (usually observed with a camera). |
| From the app | Decoded from the official Android app 1.3.5.0. Not tested on the device. |
| Inferred | A conclusion from measurements or documents. Not tested directly. |
| Not supported | The firmware rejects it. |

Reference unit: controller board EX-YW-V01S02, firmware `EXYW-A#GGMJXZ_V2.7.4#V08`, 64 × 64 panel, tested in December 2026. Hex bytes are lowercase. Integers are little-endian (LE16). A program number is what you see in the app (1-125). On the wire the index is the number minus 1: program 1 is `00`.

## Program structure

A program is a list of nodes. A node is a group of TLVs that the backpack parses on its own. The driver sends the nodes in this order:

| Order | Node | Content |
|---|---|---|
| 1 | Header node | `08` program select, `09` save flag, `0c` program, `1c` play properties, then `0d` + `1d` for each region |
| 2 | Item node (one per item) | Selector TLVs, `14` animation, optional `15` border, `11` item property |
| 3 | Chunk nodes (several per item) | Selector TLVs, `12` chunk header, `13` data |

Rules:

- Every item node and chunk node of a program starts with the 12-byte selector `09 01 S 0c 01 P 0d 01 R 0e 01 I`.
- A node is carried in a frame. The Android app merges all nodes of a program into one frame when they total at most 1152 bytes. Otherwise each node is its own frame. The driver merges consecutive nodes up to 1152 bytes. Merged nodes (header + item + first chunk) work on the device.
- A resource (image data, text data, schedule) is cut into chunks of at most 1024 bytes. A larger chunk gives error code 6.
- The backpack acknowledges every frame. See [Flow control](protocol.md#flow-control-and-timing).
- Uploading a program blanks region 0 from the header frame until the last frame (the slot is erased and rewritten). The first frame takes about 300 ms to acknowledge.

### Selector TLVs

| Tag | Length | Value | Meaning | Status |
|---|---|---|---|---|
| `09` | 1 | `S` | Save flag. `01` = write to flash, `00` = RAM only. | Verified |
| `0c` | 1 | `P` | Program index (number - 1) | Verified |
| `0d` | 1 | `R` | Region index, 0 = main region | Verified |
| `0e` | 1 | `I` | Item index in the region, 0 = first item | Verified |
| `19` | 4 | `02 P R I` | Selects an existing item. Used by `rt_show` and `text_part_update`, never in a normal upload. | Verified |

The save flag `09`:

- `01`: the content goes to flash and survives a power cut. This is what an upload uses.
- `00`: the content stays in RAM and disappears at the next power-up.
- Writing a whole program with `00` also removes the saved content of that slot. After a power cut the slot is empty (one test).
- The live window (region 1, flag `00`) does not touch the saved program.

### Limits

| Item | Value | Status |
|---|---|---|
| Programs | The backpack reports 128. Numbers 126-128 (indexes `7d`-`7f`) are temporary slots of the official app. The driver uses 1-125. | Verified (report) |
| Regions per program | 8 reported | Verified (report) |
| Items per region | 8 reported. Two items in one region were tested. | Verified (report) |
| Program order | Programs play in the order of their numbers, in a loop. Missing numbers are skipped. | Verified |
| Program duration | Loops (mode 0) or fixed seconds (mode 1). Items of one program play in turn, each for its `stay` seconds. | Verified |

## Header node tags

### `08` program select

`08 02 00 P`: `00` means "program", `P` is the program index. The same tag with other forms deletes programs (see [Delete](protocol.md#delete)).

### `1c` play properties

| Value offset | Size | Field | Meaning | Status |
|---|---|---|---|---|
| 0 | 1 | `type_bg` | Background type of the program, see [Regions and type_bg](#regions-and-type_bg) | Verified |
| 1 | 1 | Mode | `00` = play N loops, `01` = play for N seconds, `02` = play only on command | `00`, `01` Verified; `02` From the app |
| 2 | 2 | Count | LE16 loops (mode 0) or seconds (mode 1). Absent in mode 2. | Verified |
| next | 2 | `time_sync` | LE16, always `03 00` in the app and the driver. Meaning unknown. | From the app |

Layouts: `1c 06 type_bg 00 loops(LE16) 03 00` (loops), `1c 06 type_bg 01 seconds(LE16) 03 00` (seconds), `1c 04 type_bg 02 03 00` (on command).

Measured: with an image that stays 1 s, 3 loops last 3.0 s. A fixed time of 5 s lasts 5.0 s. The driver options are `--loops N` and `--seconds S` (1-65535). A [schedule](#play_list-schedule) overrides these durations.

### `0d` region and `1d` geometry

| Tag | Length | Value | Status |
|---|---|---|---|
| `0d` | 1 | `R`, region index (0-based) | Verified |
| `1d` | 9 | `x`(LE16) `y`(LE16) `w`(LE16) `h`(LE16) `bg`(1 byte) | Verified |

`bg` is the region background byte. The driver writes `00` for region 0 and the program's `type_bg` for the other regions. Regions are listed one after another in the header node. Region 0 for the full screen: `0d 01 00 1d 09 00 00 00 00 40 00 40 00 00`. Regions can overlap. A later region covers an earlier one.

### Schedule property `16`

Not tested. See [Not supported or unknown](#not-supported-or-unknown).

## Item node tags

### `14` entry animation

`14 03 model speed stay`

| Byte | Field | Meaning | Status |
|---|---|---|---|
| 0 | model | Effect number 0-30, see [Effects](#effects) | Verified |
| 1 | speed byte | `speed - 1`. The app default is speed 10 (byte `09`). The driver accepts 1-255. | Verified |
| 2 | stay | Seconds the item stays after the effect. 0 for animations (GIF). Pages and items change after this time. | Verified |

Example: `14 03 01 09 03` = model 1 (cut), speed 10, stay 3 s.

#### Effects

Observed with the text `HELLO`, speed 10. The effect starts about 0.7-1.5 s after sending.

| Model | Effect | In the app |
|---|---|---|
| 0 | Continuous scroll to the left (text enters from the right) | yes |
| 1 | Immediate (cut) | yes |
| 2 | Slides in from the right | yes |
| 3 | Slides in from the left | yes |
| 4 | Slides in from the bottom | yes |
| 5 | Slides in from the top | yes |
| 6 | Reveal from the left (letters stay in place) | no |
| 7 | Reveal from the top | no |
| 8 | Reveal from the right | no |
| 9 | Snow: dots fall from the top, very slow (first dots after about 8 s) | yes |
| 10 | Bubbles: dots rise from the bottom, very slow (about 8 s) | yes |
| 11 | Nothing within 4 s (something appeared at the edge after about 3.5 s) | no |
| 12 | Nothing within 4 s | no |
| 13 | Laser: vertical rays draw the text, then it stays | yes |
| 14 | Vertical laser (variant of 13) | no |
| 15 | Horizontal laser: a bar draws the text from the left | no |
| 16 | Curtain: two lines move from the edges to the center and reveal the text | no |
| 17 | Two lines move from the center to the sides and reveal the text | no |
| 18 | A vertical line moves right and reveals the text | no |
| 19 | A vertical line moves left and reveals the text | no |
| 20 | Interlaced rows slide in from the sides | no |
| 21 | Interlaced rows, variant | no |
| 22 | Reveal from the edges to the center | no |
| 23 | Reveal from the center to the sides | no |
| 24 | Row-wise reveal (blinds) | no |
| 25 | Row-wise reveal | no |
| 26 | Nothing within 4 s | no |
| 27 | Continuous scroll to the right | no (library only) |
| 28 | Reveal by columns | no |
| 29 | Row-wise reveal (horizontal lines) | no |
| 30 | Blink (on and off) | no |

Models 11, 12 and 26 showed nothing within 4 s. They can be very slow effects. The driver does not offer them. For model 4 the item property carries the height instead of the width (see tag `11`).

Speed measured on model 0 (continuous scroll left):

| Speed (byte = speed - 1) | 1 | 5 | 10 (app default) | 20 | 40 |
|---|---|---|---|---|---|
| px/s | 3.3 | 6.2 | 13.8 | about 83 | about 83 |

The scale is not linear. Above speed 16-20 it reaches its maximum of about 83 px/s (64 px in 0.8 s). The speed of the other effects was not measured.

### `15` border

`15 L 09 K ...`: the byte after the length is always `09`. Values 1-16 select the border.

| Border | Bytes | Look | Status |
|---|---|---|---|
| 0 | (no tag) | none | Verified |
| 1 | `15 09 09 05 08 01 03 01 0f 00 00` | red dashes running around the edge | Verified |
| 2 | `15 09 09 05 08 01 03 01 00 0f 00` | green dashes running | Verified |
| 3 | `15 09 09 05 08 01 03 01 0f 0f 00` | yellow dashes running | Verified |
| 4 | `15 09 09 05 08 01 03 01 11 00 00` | sparse red dots | Verified |
| 5 | `15 09 09 05 08 01 03 01 00 11 00` | sparse green dots | Verified |
| 6 | `15 09 09 05 08 01 03 01 11 11 00` | sparse yellow dots | Verified |
| 7 | `15 09 09 03 08 01 03 01 ff 00 00` | solid red border, blinking | Verified |
| 8 | `15 09 09 03 08 01 03 01 00 ff 00` | solid green border, blinking | Verified |
| 9 | `15 09 09 03 08 01 03 01 ff ff 00` | solid yellow border, blinking | Verified |
| 10 | `15 05 09 00 ff 00 00` | red segments running around the edge | Verified |
| 11 | `15 05 09 00 00 ff 00` | green segments running | Verified |
| 12 | `15 05 09 00 ff ff 00` | yellow segments running | Verified |
| 13 | `15 05 09 01 ff 00 00` | red segments, second kind | Verified |
| 14 | `15 05 09 01 00 ff 00` | green segments, second kind | Verified |
| 15 | `15 05 09 01 ff ff 00` | yellow segments, second kind | Verified |
| 16 | `15 12 09 05 08 04 03 01 08 1c 3e 7f` + 8 bytes `00` | red zigzag or triangle pattern | Verified |

For borders 1-9 the three last bytes are the R, G, B step masks of an 8-step cycle (Inferred). The byte before the color bytes (`05` or `03`) is the border kind. The camera sees yellow almost as white. The official app sends only the borders 0-8.

### `11` item property

`11 L` + 3 control bytes + kind byte + fields. The control bytes are `00 01 00` in the driver (mode 0, 1 loop). The app can send `01 t(LE16)` for a fixed time of t seconds (From the app).

| Item type | Kind | `11` layout |
|---|---|---|
| Text, clock | `06` | 12 bytes |
| Image or pages | `07` | 18 bytes |
| Animation with per-frame delays | `08` | 14 bytes |

#### Text and clock items (`11 0a`)

| Offset | Size | Field | Value |
|---|---|---|---|
| 0-1 | 2 | Tag and length | `11 0a` |
| 2-4 | 3 | Item control | `00 01 00` |
| 5 | 1 | Kind | `06` |
| 6 | 1 | Code page | `01` (GB2312) |
| 7 | 1 | Font | `00` |
| 8 | 1 | Size | `00` (fit), `0c`, `10`, `18`, `20` (12, 16, 24, 32 px) |
| 9 | 1 | Rotation | `00`. `03` = 90 degrees (From the app, not tested) |
| 10-11 | 2 | Gap | LE16: region width, or region height for model 4. For continuous scrolling the app uses it as the distance between the end and the restart (From the app). |

Example for 16 px text in a 64-px wide region: `11 0a 00 01 00 06 01 00 10 00 40 00`.

#### Image and pages (`11 10`)

| Offset | Size | Field | Value |
|---|---|---|---|
| 0-1 | 2 | Tag and length | `11 10` |
| 2-4 | 3 | Item control | `00 01 00` |
| 5 | 1 | Kind | `07` |
| 6 | 1 | `type_color` | `03` = R, G, B planes. `01` = red only (measured). `02` = R and G (From the app). |
| 7 | 1 | Planes per color | 1-8 accepted, only the top 5 bits are displayed. The driver sends 5 (`05`) by default. |
| 8-9 | 2 | Pages | LE16 number of pages in the data |
| 10-11 | 2 | Page delay | `ff ff` = not used (pages change after `stay` seconds). A single delay in ms is also accepted. |
| 12-13 | 2 | Width | LE16 item width (region width) |
| 14-15 | 2 | Height | LE16 item height |
| 16-17 | 2 | `len_valid` | LE16 valid length of the last page: the width, or the height for model 4 |

Example, one 64 × 64 page with 5 planes (iOS app): `11 10 00 01 00 07 03 05 01 00 ff ff 40 00 40 00 40 00`.

With several pages and delay `ff ff`, the pages change every `stay` seconds with the entry effect (measured: 1.00 s for stay 1).

#### Animation with per-frame delays (`11 0c`)

| Offset | Size | Field | Value |
|---|---|---|---|
| 0-1 | 2 | Tag and length | `11 0c` |
| 2-4 | 3 | Item control | `00 01 00` |
| 5 | 1 | Kind | `08` |
| 6 | 1 | `type_color` | `03` |
| 7 | 1 | Planes per color | `05` |
| 8-9 | 2 | Frames | LE16 number of animation frames |
| 10-11 | 2 | Width | LE16 |
| 12-13 | 2 | Height | LE16 |

The delays are in the resource data. See [Animations](#animations). The entry `14` uses `stay` 0 for animations.

### `19` selector for `rt_show` and `text_part_update`

`19 04 02 P R I` goes in front of the normal selector `09 ...` and selects an existing item. Uses: [live window](#live-window) and [`text_part_update`](#text_part_update).

## Resource chunks (`12` and `13`)

Each chunk node is the 12-byte selector + `12 07 n(LE16) k(LE16) size(LE16) type` + `13` + length + data.

| Field | Size | Value |
|---|---|---|
| `12 07` | 2 | Tag and length |
| `n` | 2 | LE16 number of chunks: `ceil(data length / 1024)` |
| `k` | 2 | LE16 chunk number, starting at 0 |
| `size` | 2 | LE16 `1024` (`00 04`) |
| `type` | 1 | Resource type: `00` program data, `03` schedule (Verified); `01` firmware, `02` pixel map, `04` gamma (From the app) |
| `13` + length | 2-4 | Data tag and length ([TLV encoding](protocol.md#tlv-encoding)) |
| data | 1-1024 | Every chunk has 1024 bytes except the last one |

The backpack probably assembles the chunks by their numbers (arrival in another order was not tested). Chunks without a preceding item node are acknowledged and ignored. An item node without `14` leaves the region black.

## Bit-plane images

Image data is a stack of 1-bit planes, one per bit of each color channel. The panel output is linear in the code (measured), which is consistent with binary-weighted planes.

| Property | Value | Status |
|---|---|---|
| Plane order | For a page: bit 7 first, down to bit 3 for 5 planes. For each bit: R, G, B. | Verified |
| Block size | `h × ceil(w / 8)` bytes per plane and color (512 B at 64 × 64) | Verified |
| Row order | Top row first | Verified |
| Bit order | Pixel x is bit `x mod 8` of byte `x div 8` (least significant bit first). The last byte of a row is padded with zeros. | Verified |
| Size per page | `planes × colors × h × ceil(w/8)`: 7680 B for 64 × 64, 5 planes, 3 colors | Verified |
| Plane count | 1-8 accepted whatever the panel reports. Only the 5 most significant bits are displayed (32 levels per color, 32768 colors). Planes 6-8 are accepted and ignored. | Verified |
| Fewer planes | Less data: 1 plane = 1536 B (8 colors), 2 = 3072 B, 3 = 4608 B | Verified |
| `type_color` | `03` = R, G, B. `01` = red only (measured). | Verified |
| Compression | None. A `YSTP01` palette image gives error code 9. | Verified |
| Gamma | The panel is linear (measured exponent about 1.0). Gamma correction is the sender's job. The official app and the driver apply `t[i] = int(((i + 0.5) / 256) ^ 1.6 × 256 - 0.5)` to every color byte before slicing (0 -> 0, 64 -> 27, 128 -> 84, 255 -> 254). | Verified |

Worked mini example (64 × 64, 5 planes): the red value of pixel (0, 0) = 255 sets bit 0 of byte 0 of the first block (bit 7, R). The green value of pixel (9, 1) = 128 sets bit 1 of byte 9 of the second block, `512 + 1 × 8 + 1` = byte 521 of the page (bit 7, G; block start 512, row 1 starts at +8, x = 9 is byte 1).

## Animations

An animation is one image item with several pages and a delay per page (`11 0c`, kind `08`).

| Part | Layout |
|---|---|
| Resource data | `n` LE16 delays (milliseconds), then `n` pages in the plane format |
| Example | Two frames of 100 ms: `64 00 64 00` + page 0 + page 1 (4 + 2 × 7680 = 15364 B, 16 chunks) |
| Entry animation | `14 03 01 09 00`: stay is 0 |
| Header | The program header carries `type_bg` 3 and the loop count (`1c 06 03 00 loops 03 00`) |

Measured: the unit is milliseconds. Delays `[100, 100]` switch every 100 ms, `[50, 150]` gives a 200 ms cycle, a single delay in the `11 10` form behaves the same. The shortest possible frame time was not measured. The official Android app sends `delay_ms / 8 * 10`, so its GIFs play about 25 % too slowly (From the app).

## Text items

Data of a text item (one chunk for short text):

| Part | Bytes | Meaning | Status |
|---|---|---|---|
| Horizontal alignment | `03 01 H` | `00` left, `01` center, `02` right | Verified |
| Vertical alignment | `03 00 V` | `01` center (the driver always sends this). `00` top and `02` bottom: From the app. | Verified (center) |
| Piece | `00 R G B r g b text` | Foreground color R, G, B, background color r, g, b, then the text | Verified |

- Text encoding is GB2312: ASCII and Chinese characters work. Polish and other characters outside GB2312 cannot be sent as text. Send them as an image.
- Sizes 12, 16, 24, 32 and 0 (fit) were tested. Size 12 looks the same as 16. Size 32 is slightly larger than 24. Size 0 fills the full width with the text. Other sizes were not tested.
- Foreground and background colors are in R, G, B order (red = `ff 00 00`).
- The background color appears only as a rectangle behind the text, not on the rest of the region.
- Long text wraps by character, not by word.
- A line-break character in the text was not tested.
- Several pieces with different colors can follow each other in one item (each extra piece costs 7 bytes). Not tested.
- The format block can also carry rotation and spacing tags (From the app, not tested).

### Clock tokens

A clock item is a text item whose text contains tokens `06 digits field`. The backpack replaces each token with the live value from its own clock. Set the clock first ([Clock](protocol.md#clock)).

| Token | Bytes | Shows | Status |
|---|---|---|---|
| `{YYYY}` | `06 04 00` | Year, 4 digits | Verified |
| `{YY}` | `06 02 00` | Year, 2 digits | Verified |
| `{MM}` | `06 02 01` | Month | Verified |
| `{DD}` | `06 02 02` | Day | Verified |
| `{hh}` | `06 02 03` | Hour, 24 h | Verified |
| `{mm}` | `06 02 04` | Minute | Verified |
| `{ss}` | `06 02 05` | Second | Verified |
| weekday | `06 00 06 02 07` + GB2312 weekday names | Weekday in Chinese | From the app |

Other characters in the text are literal. `{hh}:{mm}` is `06 02 03 3a 06 02 04`. The format `{DD}.{MM}.{YY}` showed `09.12.26`. There is no 12-hour token. The app library also defines countdown and sensor tokens. They were not tested.

After a power-up the clock restarts at 2000-01-01 00:00, so clock items show a wrong time until you set the clock.

## Regions and type_bg

The program's `type_bg` (first byte of `1c`) and the `bg` byte of the other regions control how a text region and a picture region combine. Test: two overlapping 64 × 64 regions, text in region 0, image in region 1, `bg` = `type_bg`.

| type_bg | Effect | Status |
|---|---|---|
| 0 | Only the image is visible: the later region covers the earlier one | Verified |
| 1 | The image shows only inside the letters of the text (texture fill). The app forces white text for this type. | Verified |
| 3 | Text on top of the image (the image is the background). Also used for image and animation programs with a single region. | Verified |
| 4 | Text on top of the image (same look as 3) | Verified |

Other tested layouts: two 64 × 32 regions (text strip and image strip), and four 32 × 32 regions (two texts, two images).

## Live window

The live window is region 1 written with `rt_show` over program 1. It updates part of the screen without blanking and without a flash write. The driver command is `ledpack live`.

| Step | Node | Bytes |
|---|---|---|
| 1. Region | Region node | `09 01 00 0c 01 00 0d 01 01 1d 09 x y w h 00` (x, y, w, h LE16) |
| 2. Item | Item node | `19 04 02 00 01 00` + `09 01 00 0c 01 00 0d 01 01 0e 01 00` + `14 03 01 09 03` + `11 10 ...` (with the window's width and height) |
| 3. Data | Chunk nodes | Selector `09 01 00 0c 01 00 0d 01 01 0e 01 00` + `12 07 ...` + `13 ...` |

Behavior:

| Property | Value | Status |
|---|---|---|
| Blanking | None. The old window content stays until the last chunk arrives. Brightness dips at most 1-3 %. Writing region 0 with `rt_show` blanks it from the item node on. | Verified |
| Where | Works over any stored program. The window belongs to program 1: with several programs it is visible only while program 1 plays. Another program index was not tested. | Verified |
| Window size | Any width, any height inside the screen. Rows are padded to whole bytes. Tested: 64 × 64, 32 × 32, 16 × 16, width 12. | Verified |
| Move or resize | A new region node with another rectangle moves the window. Shrinking leaves the old part on the screen. | Verified |
| Lifetime | Stays until a program upload. Survives `play all` and power off/on of the screen. Disappears at a power cut. Program 1 stays intact. | Verified |
| Speed | 16 × 16 at 5 planes (480 B) and 32 × 32 at 2 planes (768 B) fit in one frame: 50-150 ms. The full 64 × 64 at 5 planes takes 0.5-0.6 s. | Verified |

To remove the window, send a region node with a 0 × 0 rectangle and then `play all` (`18 03 00 00 ff`):

```text
09 01 00 0c 01 00 0d 01 01 1d 09 00 00 00 00 00 00 00 00 00
```

The backpack does not redraw the uncovered pixels by itself. They stay black (or keep remains of the window) until `play all` restarts playback. `idscreen off` and `power on` do not help.

## `play_list` schedule

The schedule is a resource of type `03` without a program selector. The chunk nodes have no `09`, `0c`, `0d` or `0e` bytes.

| Part | Layout |
|---|---|
| Chunk header | `12 07 n(LE16) k(LE16) 00 04 03`, then `13` + length + data |
| Data | `count` (LE16) and `count` pairs of `seconds` (1 byte) and `P` (program index = number - 1) |
| Cycle | The pairs run from 00:00 of the backpack clock. The driver fills the whole day (86400 s) by repeating the cycle. |
| Maximum | 18000 pairs |

Rules:

- A pair lasts 1-255 s. A longer stay is split into several pairs. When the last piece is exactly 255 s, one more pair `(0, P)` follows. Both forms were tested with 265 s and 255 s: the boundaries are correct within about 0.5 s with no visible break.
- The cycle is aligned to midnight of the backpack clock. To start the first entry at a given moment, the driver offsets the cycle by the current time of day.
- The schedule controls order and durations. The `1c` times of the programs are ignored.
- A new schedule replaces the old one. It takes effect about 1 s after the last frame.
- A gap (program index `ff`), a missing program and the end of the schedule give the normal rotation from program 1.
- It survives a power cut. For the interaction with `play`, see [Schedule and cancel](protocol.md#schedule-play_list-and-cancel) in the protocol reference.
- End it with `27 00`.

Example: program 2 all day = 339 pairs. The data are `53 01`, then 338 × `ff 01`, then `d2 01` (210 s). 338 × 255 + 210 = 86400 s. The node: `12 07 01 00 00 00 00 04 03 13 82 a8 02` + 680 data bytes. As a frame (sno 1) it has 705 bytes.

Cycle of programs 3, 2, 1, 6 s each: 14400 pairs, 28802 bytes of data, 29 chunks.

## `text_part_update`

`text_part_update` replaces one item of a stored program in place. It takes about 0.3 s, does not blank the screen, and the change survives a power cut (save flag `01`).

The nodes are those of a normal text item (item node and chunk nodes) with `19 04 02 P R I` in front of the item node. There is no program header node.

Example node (program 2, region 0, item 0, 16 px text, model 1):

```text
19 04 02 01 00 00 09 01 01 0c 01 01 0d 01 00 0e 01 00 14 03 01 09 03 11 0a 00 01 00 06 01 00 10 00 40 00
```

It also replaces an image item with the text. The program keeps its duration (`1c`). The driver command is `ledpack text ... --update`.

## Worked examples

The upload and live window examples are for program 1 (index `00`) on a 64 × 64 screen. The `play` and schedule examples use program 2 (index `01`). Frames use the driver's sno `0xFFFF0001` and following numbers.

### HELLO text in one frame

Red text `HELLO`, size 16, left aligned, vertically centered, continuous scroll left (model 0), speed 10. Three nodes with 32, 29 and 41 bytes fit in one frame of 114 bytes.

```text
aa 55 ff ff 6c 00 01 00 c1 02
08 02 00 00 09 01 01 0c 01 00 1c 06 00 00 01 00 03 00 0d 01 00 1d 09 00 00 00 00 40 00 40 00 00
09 01 01 0c 01 00 0d 01 00 0e 01 00 14 03 00 09 03 11 0a 00 01 00 06 01 00 10 00 40 00
09 01 01 0c 01 00 0d 01 00 0e 01 00 12 07 01 00 00 00 00 04 00 13 12 03 01 00 03 00 01 00 ff 00 00 00 00 00 48 45 4c 4c 4f
e7 08
```

(Line breaks are for reading. The frame is one byte string.)

| Bytes | Meaning |
|---|---|
| `aa 55 ff ff 6c 00 01 00 c1 02` | Header: length `6c` = 108 = 4 + 102 + 2, sno 1, type `c1`, sub `02` (set) |
| Node 1 | `08 02 00 00` program 1. `09 01 01` flash. `0c 01 00`. `1c 06 00 00 01 00 03 00`: type_bg 0, mode 0, 1 loop, time_sync 3. `0d 01 00 1d 09 00 00 00 00 40 00 40 00 00`: region 0 at (0, 0), 64 × 64, bg 0 |
| Node 2 | Selector `09 01 01 0c 01 00 0d 01 00 0e 01 00`. `14 03 00 09 03`: model 0, speed byte 9, stay 3. `11 0a 00 01 00 06 01 00 10 00 40 00`: text item, size 16, gap 64 |
| Node 3 | Selector. `12 07 01 00 00 00 00 04 00`: 1 chunk, number 0, size 1024, type 0. `13 12`: 18 data bytes. Data: `03 01 00` left, `03 00 01` vertical center, `00 ff 00 00 00 00 00` red on black, then `48 45 4c 4c 4f` "HELLO" |
| `e7 08` | Checksum `0x08e7` |

### 64 × 64 image upload (first frames)

The iOS app 2.5.30 sends a 64 × 64 image as 10 frames. All of them are `set` frames. The first two:

Frame 1 (sno 1, header node, 32 bytes of data):

```text
aa 55 ff ff 26 00 01 00 c1 02 08 02 00 00 09 01 01 0c 01 00 1c 06 03 00 01 00 03 00 0d 01 00 1d 09 00 00 00 00 40 00 40 00 00 e6 04
```

Frame 2 (sno 2, item node, 35 bytes of data):

```text
aa 55 ff ff 29 00 02 00 c1 02 09 01 01 0c 01 00 0d 01 00 0e 01 00 14 03 01 09 03 11 10 00 01 00 07 03 05 01 00 ff ff 40 00 40 00 40 00 34 07
```

Frames 3 to 10 are the 8 chunk nodes (sno 3-10). The start of frame 3:

```text
aa 55 ff ff 1f 04 03 00 c1 02 09 01 01 0c 01 00 0d 01 00 0e 01 00 12 07 08 00 00 00 00 04 00 13 82 00 04 <1024 data bytes> <checksum>
```

Frame 3 has 1061 bytes. The last chunk (frame 10, chunk 7) has `12 07 08 00 07 00 00 04 00 13 82 00 02` and 512 data bytes, 549 bytes in the frame. Data are 7680 bytes: 15 blocks of 512 B ([Bit-plane images](#bit-plane-images)). The program header uses `type_bg` 3 (`1c 06 03 00 01 00 03 00`).

The driver merges nodes up to 1152 bytes: frame 1 holds the header, the item node and the whole first chunk (1116 bytes of nodes), so the same image takes 8 frames instead of 10.

### Two-frame animation property

Item node of a 2-frame animation with 100 ms per frame, 64 × 64, 5 planes (31 bytes):

```text
09 01 01 0c 01 00 0d 01 00 0e 01 00 14 03 01 09 00 11 0c 00 01 00 08 03 05 02 00 40 00 40 00
```

Fields: selector, `14 03 01 09 00` (model 1, speed 10, stay 0), `11 0c` + `00 01 00` control, kind `08`, `03` colors, `05` planes, `02 00` 2 frames, `40 00` width, `40 00` height. The data: 4 + 2 × 7680 = 15364 bytes in 16 chunks. The first chunk node starts:

```text
09 01 01 0c 01 00 0d 01 00 0e 01 00 12 07 10 00 00 00 00 04 00 13 82 00 04 64 00 64 00 <page 0 planes ...>
```

The first four data bytes `64 00 64 00` are the two delays (100 ms each). The last chunk (number 15) has 4 data bytes: `12 07 10 00 0f 00 00 04 00 13 04 ...`.

### Live window 16 × 16 in one frame

Window at (24, 24), size 16 × 16, 3 planes (288 data bytes). All three nodes fit in one frame of 386 bytes (length field `7c 01`). An all-black window:

```text
aa 55 ff ff 7c 01 01 00 c1 02
09 01 00 0c 01 00 0d 01 01 1d 09 18 00 18 00 10 00 10 00 00
19 04 02 00 01 00 09 01 00 0c 01 00 0d 01 01 0e 01 00 14 03 01 09 03 11 10 00 01 00 07 03 03 01 00 ff ff 10 00 10 00 10 00
09 01 00 0c 01 00 0d 01 01 0e 01 00 12 07 01 00 00 00 00 04 00 13 82 20 01 <288 bytes 00>
ba 08
```

| Node | Meaning |
|---|---|
| Region | Region 1 at x = `18 00` (24), y = `18 00` (24), w = `10 00` (16), h = `10 00` (16), bg `00`. Save flag `00`. |
| Item | `19 04 02 00 01 00`: item 0 of region 1 of program 1. `14 03 01 09 03`. `11 10 ... 07 03 03 01 00 ff ff 10 00 10 00 10 00`: kind 7, 3 colors, 3 planes, 1 page, 16 × 16 |
| Chunk | 1 chunk of 288 bytes (`13 82 20 01`) = 3 planes × 3 colors × 16 rows × 2 bytes |

### Play program 2 for 5 seconds

```text
aa 55 ff ff 0e 00 01 00 c1 02 18 06 02 01 00 01 05 00 f6 03
```

Data `18 06 02 01 00 01 05 00`: dispatch mode 2, program index `01` (program 2), ignore `00`, `PT` = `01` (seconds), N = 5. After 5 s the normal rotation continues with the next program.

### Schedule: one program all day

Program 2 all day (sno 1). The frame has 705 bytes; 676 of them are the 338 pairs `ff 01`.

```text
aa 55 ff ff bb 02 01 00 c1 02 12 07 01 00 00 00 00 04 03 13 82 a8 02 53 01 ff 01 ff 01 ... ff 01 d2 01 05 59
```

| Bytes | Meaning |
|---|---|
| `12 07 01 00 00 00 00 04 03` | 1 chunk, number 0, size 1024, type 3 (schedule) |
| `13 82 a8 02` | 680 data bytes |
| `53 01` | 339 pairs |
| `ff 01` (× 338) | 255 s of program index 1 |
| `d2 01` | 210 s of program index 1 |
| `05 59` | Checksum |

## Not supported or unknown

| Item | Status |
|---|---|
| `YSTP01` palette image (property `11 04 control 0a`) | Not supported: error code 9 as live content and as a program |
| Schedule property `16` (date range, weekdays, time periods) | From the app, not tested. Layout: `16 L 00 yL yH mo d yL yH mo d week n (h1 m1 h2 m2)*n`, `L` = 4n + 11. Which weekday is day 1 is unknown. |
| Play mode 2 (`1c 04 type_bg 02 03 00`, play only on command) | From the app, not tested |
| Meaning of `time_sync` (`03 00`) in `1c` | Unknown |
| Per-item control `01 t` (fixed time per item) and loop counts other than 1 per item | From the app, not tested |
| Text rotation (`11` rotation byte, format tags `02`), line spacing, character spacing | From the app, not tested |
| Line-break character in text | Not tested |
| Text sizes other than 0, 12, 16, 24, 32 | Not tested |
| Several color pieces in one text item | Not tested |
| Continuous scrolling of pictures (model 0 with `len_valid`) | From the app, not tested |
| `type_color` 2 (R and G) | From the app, not tested |
| Shortest animation frame time | Not measured |
| Speed of effects other than model 0 | Not measured |
| Live window over a program other than program 1 | Not tested |
| Weather, countdown, temperature and speech items of the library | Not tested (need sensors or speaker hardware) |
