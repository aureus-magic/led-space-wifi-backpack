# Command-line reference

This page lists every command and option of the `ledpack` driver. Statuses refer to the reference unit (controller board EX-YW-V01S02, firmware `EXYW-A#GGMJXZ_V2.7.4#V08`).

## Synopsis

```text
ledpack [--host IP] [--version] COMMAND [options]
```

Without installation, run the script from the repository folder:

```bash
python3 ledpack.py [--host IP] [--version] COMMAND [options]
```

The other pages use `ledpack COMMAND`. The driver needs Python 3.9 or later and no packages. [Pillow](https://pypi.org/project/pillow/) is optional (see [Image input](#image-input)).

The computer must be on the backpack's Wi-Fi network (SSID `YS` followed by the device ID). See [Connect to the backpack](../how-to/connect-to-the-backpack.md).

## Global options

| Option | Values | Default | Description |
|---|---|---|---|
| `--host IP` | IPv4 address | `192.168.43.1` | Backpack address. `255.255.255.255` broadcasts, like the official app. Give `--host` before the command. |
| `--version` | | | Print the driver version and exit. |
| `-h`, `--help` | | | Print help. Works after any command, for example `ledpack text -h`. |

The driver sends UDP from local port 9001 to port 9090. The backpack answers only to source port 9001. See [Protocol](protocol.md).

## Behavior that applies to all commands

- Every command except `info`, `get`, `live` and `play` first sets the backpack clock to the computer's time. The clock has no battery: it restarts at 2000-01-01 00:00 after every power-off and runs about 0.1 % slow.
- A command that succeeds prints `ok` (`info` and `get` print the values instead, `selftest` prints `selftest ok`).
- Arguments are checked before anything is sent. A bad argument exits with status 1 and a message.
- On macOS, when the backpack does not answer (and `--host` starts with `192.168.43.`) and the Wi-Fi interface has no IPv4 address, the driver switches Wi-Fi off and on once, waits for macOS to rejoin a known network and retries. If the Mac is on another network, the driver prints a message and does not touch Wi-Fi. On Linux there is no automatic rejoin. See [Troubleshooting](../how-to/troubleshooting.md).
- Program numbers are 1-125. On the wire the index is the number minus 1.

## Exit status

| Status | Meaning |
|---|---|
| 0 | The command succeeded. |
| 1 | An error. The driver prints `error: MESSAGE` to the standard error stream. Argument errors print their own message. |
| 2 | `argparse` rejected the command line (unknown option or invalid choice). |

## Error codes from the backpack

The backpack acknowledges every frame. The first data byte of the acknowledgement is the error code (0 = OK). A nonzero code makes the driver stop with `the device rejected ...` and the code.

| Code | Meaning |
|---|---|
| 3 | The firmware does not support the command (Not supported). |
| 6 | A chunk is larger than 1024 B. |
| 7 | Nothing to resume. `play all` accepts this code as success (the backpack already plays all programs). |
| 9 | Unknown data format, for example the palette format `YSTP01`. |
| 255 | Rejected without a code (an empty acknowledgement). |

If the backpack does not answer within 2 s, the driver sends the frame again, up to 3 times. Then it stops with `no answer from HOST:9090`.

## Image input

Used by `image` and `live`.

| Source | What works |
|---|---|
| Always | Binary PPM (P6, 8-bit) and uncompressed 24-bit or 32-bit BMP of exactly the target size (64 × 64 for `image`; the W × H of `--rect` for `live`). |
| Pillow installed (`python3 -m pip install pillow`) | Any format Pillow reads (PNG, JPEG, GIF, WebP and more) at any size. Animated GIF, PNG and WebP files give all animation frames with their own delays. Delays of 10 ms or less count as 100 ms, like web browsers. |
| macOS without Pillow | Any format `sips` reads, at any size. Only the first animation frame. |
| Linux without Pillow | Only the exact-size PPM or BMP above. |

The driver scales images of another size to fit inside the target and keeps the aspect ratio. The rest of the screen is black. Transparent areas become black. With Pillow, phone photos are rotated by their EXIF tag. The driver applies gamma 1.6, like the official app, unless you give `--raw`. See [Display and color](../explanation/display-and-color.md).

## Program options

`image`, `text` and `clock` share these options. They write a program into the backpack's flash. See [Manage programs](../how-to/manage-programs.md).

| Option | Values | Default | Description |
|---|---|---|---|
| `--pgm N` | 1-125 | 1 | Program number. The command replaces the program that has this number. |
| `--anim N` | see [Entry effects](#entry-effects) | 1 (instant) | Entry effect. |
| `--speed N` | 1-255 | 10 | Effect speed. The scale is nonlinear. Measured on continuous scrolling: 10 is about 14 px/s, and from about 16-20 the maximum is about 83 px/s. |
| `--stay N` | 0-255 | 3 | Dwell time in seconds. For pages, the time of each page. |
| `--border N` | 0-16 | 0 (none) | Border around the screen. See [Borders](#borders). |
| `--loops N` | 1-65535 | 1 | How many times the program plays its items before the next program. |
| `--seconds S` | 1-65535 | none | Play the program for S seconds instead of `--loops`. |

### Entry effects

`--anim N` accepts these numbers. The descriptions come from camera observations (Verified). Numbers 11, 12 and 26 are not defined.

| N | Effect |
|---|---|
| 0 | continuous scroll left |
| 1 | instant |
| 2 | slide in from the right |
| 3 | slide in from the left |
| 4 | slide in from the bottom |
| 5 | slide in from the top |
| 6 | reveal from the left |
| 7 | reveal from the top |
| 8 | reveal from the right |
| 9 | snow (slow) |
| 10 | bubbles (slow) |
| 13 | vertical laser |
| 14 | vertical laser 2 |
| 15 | horizontal laser |
| 16 | curtain to the center |
| 17 | curtain from the center |
| 18 | line to the right |
| 19 | line to the left |
| 20 | interlaced rows |
| 21 | interlaced rows 2 |
| 22 | from the edges |
| 23 | from the center |
| 24 | blinds |
| 25 | row by row |
| 27 | continuous scroll right |
| 28 | column by column |
| 29 | horizontal lines |
| 30 | blink |

### Borders

| `--border` | Border |
|---|---|
| 0 | none |
| 1, 2, 3 | running dashed line: red, green, yellow |
| 4, 5, 6 | sparse dots: red, green, yellow |
| 7, 8, 9 | blinking solid line: red, green, yellow |
| 10, 11, 12 | segments moving around the edge: red, green, yellow |
| 13, 14, 15 | segments moving around the edge, second kind: red, green, yellow |
| 16 | red zigzag pattern |

Borders 1-16 were checked with a camera (Verified).

## Commands

### selftest

Tests the frame encoder and decoder without a device. It also starts a fake device on `127.0.0.1` port 9090 and sends it a few frames, so port 9090 on the computer must be free.

```text
ledpack selftest
```

- Prints `selftest ok` when all checks pass.
- Does not touch the network beyond the loopback interface.

### info

Prints the device ID, firmware version, model, clock, brightness and screen state.

```text
ledpack info
```

- Prints the `dev_info` fields (`id_dev`, `version`, `model`, `expend`, `cid`), then `clock`, `bright` and `screen` lines.
- The clock line shows the offset to the computer's time in seconds.
- If a daily timer from the official app is active, the screen and brightness lines say so and name the command that clears it (`power on`, `light N`).
- Does not set the clock.

### get

Sends one `get` query and prints the result.

```text
ledpack get NAME
```

| Argument | Values | Description |
|---|---|---|
| `NAME` | `param_net`, `param_gprs`, `param_svr`, `power`, `clock`, `light`, `dev_info`, `config_res`, `param_dev`, `baudrate`, `param_wifi`, `param_timing`, `sync`, `delay_start`, `pgm_flicker`, `ts_pgm_upload`, `rotate`, `bluetooth` | Parameter to read. |

- `dev_info`, `clock`, `light` and `power` are decoded. Other names print `tag N:` followed by the raw bytes (and the text, if printable).
- `param_net`, `param_wifi` and `param_svr` can contain network names and passwords. Do not post their output.
- Does not set the clock.
- Example: `ledpack get light`

### light

Sets the brightness.

```text
ledpack light LEVEL
```

| Argument | Values | Description |
|---|---|---|
| `LEVEL` | 1-15 | 15 = 100 %, 8 = 25 %, 1 = 6.6 %. |

- The backpack keeps the level after power-off.
- The driver reads the current level first and sends nothing if it is already set, to spare the flash.
- Clears an hourly brightness list set by the official app.
- Example: `ledpack light 8`

### power

Turns the screen on or off.

```text
ledpack power on|off
```

- `off` blanks the panel. The backpack still draws power.
- Clears the screen-on period set by the official app.
- Example: `ledpack power off`

### image

Shows one or more images as a program.

```text
ledpack image [program options] [--delay MS [MS ...]] [--raw] PATH [PATH ...]
```

| Option | Values | Default | Description |
|---|---|---|---|
| `PATH` | one or more files | required | Images. An animated GIF, PNG or WebP gives all its frames (Pillow). See [Image input](#image-input). |
| `--delay MS ...` | 1-65535 each | none | Time of each animation frame in ms, one value per frame over all files. Needs at least 2 frames. Overrides the delays of animated files. |
| `--raw` | flag | off | Skip the gamma 1.6 correction. |
| program options | | | See [Program options](#program-options). |

- Saves the result as program `--pgm` (default 1) in flash. Region 0 goes dark while the upload runs.
- Several still images without `--delay` become pages that change every `--stay` seconds with the chosen effect.
- With `--delay`, or with an animated file, the frames play as an animation. Without `--delay`, the delays come from the animated file.
- Sets the clock first.
- Examples:

```bash
ledpack image photo.jpg
ledpack image cat.gif --pgm 2
ledpack image a.png b.png --delay 200 200
```

See [Show images and animations](../how-to/show-images-and-animations.md).

### text

Shows text that the backpack draws with its built-in font.

```text
ledpack text [program options] [--size N] [--color RRGGBB] [--bg RRGGBB] [--align A] [--update] TEXT
```

| Option | Values | Default | Description |
|---|---|---|---|
| `TEXT` | GB2312 characters | required | ASCII and Chinese characters. Other characters (for example Polish letters) exit with an error. Draw such text as an image. Long text wraps by character. |
| `--size N` | 0, 12, 16, 24, 32 | 16 | Font height. 0 fits the text automatically. 12 looks like 16 on the reference unit. |
| `--color RRGGBB` | six hex digits | `ff0000` | Text color. |
| `--bg RRGGBB` | six hex digits | `000000` | Background color. The background fills only a rectangle around the letters. |
| `--align A` | `left`, `center`, `right` | `center` | Horizontal alignment. The text is always centered vertically. |
| `--update` | flag | off | Replace item 1 of program `--pgm` with this text (also if it is an image). `--loops` and `--seconds` have no effect. |
| program options | | | See [Program options](#program-options). |

- Without `--update`, the command writes a new program and the screen blanks during the upload.
- With `--update`, the new text appears in about 0.3 s without blanking, and it is saved permanently. The program must already exist.
- Sets the clock first.
- Examples:

```bash
ledpack text "HELLO" --color ffff00 --anim 0
ledpack text "12" --update --pgm 2
```

See [Show text and clock](../how-to/show-text-and-clock.md).

### clock

Shows a live clock that the backpack updates from its own clock.

```text
ledpack clock [program options] [--size N] [--color RRGGBB] [FORMAT]
```

| Option | Values | Default | Description |
|---|---|---|---|
| `FORMAT` | text with tokens | `{hh}:{mm}` | Any text mixed with the tokens below. |
| `--size N` | 0, 12, 16, 24, 32 | 16 | Font height. |
| `--color RRGGBB` | six hex digits | `00ff00` | Text color. |
| program options | | | See [Program options](#program-options). |

Clock tokens:

| Token | Meaning |
|---|---|
| `{YYYY}` | year, 4 digits |
| `{YY}` | year, 2 digits |
| `{MM}` | month |
| `{DD}` | day |
| `{hh}` | hour |
| `{mm}` | minute |
| `{ss}` | second |

- Saves the result as a program in flash.
- The command sets the backpack clock first. After a power-off the clock restarts at 2000-01-01, so run any command that sets the clock again (for example `ledpack settime`).
- Example: `ledpack clock "{DD}.{MM}.{YY}" --pgm 3`

### settime

Sets the backpack clock to the computer's time.

```text
ledpack settime
```

- Sets the clock to the computer's time plus 0.5 s (rounding).
- Every command except `info`, `get`, `live` and `play` does this too.

### live

Shows an image at once, without saving it and without blanking, in a window over the programs.

```text
ledpack live [--rect X Y W H] [--bits N] PATH
ledpack live --off
```

| Option | Values | Default | Description |
|---|---|---|---|
| `PATH` | one file | required unless `--off` | Image. Scaled to W × H. |
| `--rect X Y W H` | integers inside the 64 × 64 screen | `0 0 64 64` | Window position and size. A smaller window is faster. |
| `--bits N` | 1-5 | 5 | Bits per color. 5 gives 32 levels per color (the backpack shows no more). 1 gives 8 colors and is about 4 times faster. |
| `--off` | flag | off | Remove the live window and return to the programs (sends `play all`). |

- The window belongs to program 1. With several programs you see it only while program 1 plays. `ledpack play 1` shows only program 1.
- The window is not saved. It disappears at power-off, and program 1 stays.
- Typical times (Verified): about 0.6 s for the full screen, about 0.1 s for a 16 × 16 window with `--bits 3`.
- Does not set the clock.
- Examples:

```bash
ledpack live photo.png
ledpack live icon.png --rect 24 24 16 16 --bits 3
ledpack live --off
```

See [Update the screen live](../how-to/update-the-screen-live.md).

### play

Chooses which program plays. It acts only in RAM and is lost at power-off.

```text
ledpack play N [--seconds S | --loops K]
ledpack play all
ledpack play next
```

| Argument | Values | Description |
|---|---|---|
| `N` | 1-125 | Play only program N. Permanent until you give another `play` command (the driver sends 32767 s, like the app). |
| `all` | | Play all programs in turn again. It starts from the program before the current one. The first time after power-on it starts from the last one. This is firmware behavior. |
| `next` | | Show the next program at once, then continue the normal change. Also ends `play N`. |
| `--seconds S` | 1-65535 | With `N`: play the program for S seconds, then continue with the normal change from the next program. |
| `--loops K` | 1-65535 | With `N`: play the program K times, then continue the same way. Give only one of `--seconds` and `--loops`. |

- `play all` treats error code 7 (already playing all) as success.
- The picture appears about 30-90 ms after a `play N` command, so you can switch between stored programs as an animation.
- Does not set the clock.
- Examples:

```bash
ledpack play 2
ledpack play 2 --seconds 5
ledpack play all
```

See [Manage programs](../how-to/manage-programs.md).

### order

Sets the order and times of programs without uploading them again. This is the daily schedule (`play_list`).

```text
ledpack order [--seconds S] N[:S] [N[:S] ...]
ledpack order off
```

| Argument | Values | Default | Description |
|---|---|---|---|
| `N[:S]` | N 1-125, S 1-86400 | S = `--seconds` | Program number and its time in seconds. The list repeats through the whole day. |
| `--seconds S` | 1-86400 | 10 | Time of an entry that has no `:S`. |
| `off` | | | End the schedule. All programs play in turn again. |

- The cycle is aligned to 00:00 of the backpack clock. The first entry of the list starts when the command arrives (accuracy about 1 s). The command sets the clock first.
- Times from `order` replace the times of the programs.
- The schedule is saved. It survives power-off. Only `order off` ends it. `play N` plays N permanently, but `play all`, `play next` and uploading a program of the schedule do not end the schedule. After one program the screen returns to the schedule.
- A gap, a missing program and the end of the schedule mean the normal change from program 1.
- The schedule holds at most 18000 segments per day (an average of at least 5 s per entry). The driver rejects longer lists before it sends anything.
- Example: `ledpack order 3 1 2:20` plays program 3 for 10 s, program 1 for 10 s and program 2 for 20 s, in a loop.

See [Device memory](../explanation/device-memory.md).

### delete

Deletes programs.

```text
ledpack delete N [N ...]
```

| Argument | Values | Description |
|---|---|---|
| `N` | 1-125 | Program numbers. Several numbers go in one command. |

- Example: `ledpack delete 2 5`

### clear

Deletes all programs.

```text
ledpack clear --yes
```

| Option | Description |
|---|---|
| `--yes` | Required. Without it the command exits with an error. You cannot undo the deletion. |

### idscreen

Shows the firmware version screen.

```text
ledpack idscreen on|off
```

- `on` shows the firmware version screen. `off` returns to the programs.

### blank

Blanks the screen for a short time between programs.

```text
ledpack blank N MS
```

| Argument | Values | Description |
|---|---|---|
| `N` | 1-255 | Blank after every N programs. |
| `MS` | 1-2147483647 | Blank time in ms. |

- `ledpack blank 0 0` turns the blanking off. Both values must be 0 together.
- The setting is the firmware parameter `pgm_flicker`.
- Example: `ledpack blank 3 500`

## See also

- [Python API](python-api.md)
- [Protocol](protocol.md)
- [Show images and animations](../how-to/show-images-and-animations.md)
- [Show text and clock](../how-to/show-text-and-clock.md)
- [Update the screen live](../how-to/update-the-screen-live.md)
- [Manage programs](../how-to/manage-programs.md)
- [Device memory](../explanation/device-memory.md)
- [Transfer speed](../explanation/transfer-speed.md)
