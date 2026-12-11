# Show images and animations

This guide shows how to put a picture, an animated GIF, or a slideshow on the screen as a program.

## Before you begin

- Connect to the backpack: see [Connect to the backpack](connect-to-the-backpack.md).
- Install the driver as described in the README. Without installing, run `python3 ledpack.py <command>` from the repository folder instead of `ledpack <command>`.
- Optional: install Pillow to read PNG, JPEG, GIF, and other formats on any system (see "Supported input" below).

## Show a picture

1. Show the test image from the repository:

   ```bash
   ledpack image examples/test-pattern.ppm
   ```

   The command prints `ok`. The screen shows four quadrants (red top left, green top right, blue bottom left, white bottom right), a gray ramp across the middle, and a 1 px white border. The picture is stored as program 1 and replaces the previous content of program 1.

2. Show your own picture:

   ```bash
   ledpack image photo.jpg
   ```

## Supported input

| Input | Needs | Notes |
|---|---|---|
| Binary PPM (P6, 8-bit), uncompressed 24-bit or 32-bit BMP | Nothing | Must be exactly 64 × 64. |
| PNG, JPEG, GIF, WebP, and any other format Pillow reads | Pillow, any OS | Any size. Animated GIF, PNG, and WebP files give all animation frames. |
| Any format that `sips` reads | macOS without Pillow | Any size. First animation frame only. |
| Anything other than 64 × 64 PPM or BMP | Linux without Pillow | Not accepted. |

Install Pillow with:

```bash
python3 -m pip install pillow
```

A picture of another size is scaled to fit inside the screen with its aspect ratio kept. The rest of the screen is black. Transparent areas become black. With Pillow, the driver rotates phone photos by their EXIF orientation tag.

## Show an animated GIF

1. Run:

   ```bash
   ledpack image cat.gif
   ```

   With Pillow, the backpack plays all animation frames with the delays stored in the file. A delay of 10 ms or less counts as 100 ms, like in web browsers.

2. To set your own timing, add `--delay` with one value in milliseconds per animation frame:

   ```bash
   ledpack image cat.gif --delay 100 100 200 100
   ```

   `--delay` needs at least 2 animation frames. It replaces the delays from the file.

Each additional 64 × 64 animation frame adds 7,680 B to the upload, about 0.5 s at the measured 16 KB/s. Animations with 2 frames were tested on the device; the largest animation the backpack accepts is not known (see [Limitations](../explanation/limitations.md)).

## Show a slideshow

1. Give several files and no `--delay`:

   ```bash
   ledpack image a.png b.png c.png --stay 5
   ```

   Each file is one page. The pages change every `--stay` seconds (default 3, range 0 to 255).

2. To play the files as an animation instead, add `--delay` with one value per file:

   ```bash
   ledpack image a.png b.png c.png --delay 200 200 200
   ```

   `--delay` takes the values over all files, one per animation frame.

## Choose an effect and a border

| Option | Meaning |
|---|---|
| `--anim N` | Entry effect (default 1, immediate). The values are listed in the [command line reference](../reference/command-line.md). |
| `--speed 1..255` | Speed of the effect (default 10). |
| `--stay 0..255` | Seconds the content stays (default 3). |
| `--border 0..16` | Frame around the screen (default 0, none): 1 to 3 running dashed line, 4 to 6 dotted line, 7 to 9 blinking solid line (each group red, green, yellow), 10 to 15 moving segments, 16 zigzag. |

Example:

```bash
ledpack image photo.jpg --anim 2 --speed 20 --border 3
```

## Set how long a program plays

By default the backpack plays a program once and then moves to the next program.

| Option | Meaning |
|---|---|
| `--loops N` | Play the content N times (1 to 65535, default 1). |
| `--seconds S` | Play the program for S seconds (1 to 65535). Use it instead of `--loops`. |

```bash
ledpack image cat.gif --seconds 30
```

## Store several programs

The default program number is 1, and a new picture replaces it. Use `--pgm` to store pictures in other numbers (1 to 125):

```bash
ledpack image a.png --pgm 1
ledpack image b.png --pgm 2
```

The backpack plays programs in number order. See [Manage programs](manage-programs.md).

## Turn off the gamma correction

The driver applies a gamma of 1.6, like the official app, so that pictures look right on the panel. To send the colors unchanged, add `--raw`:

```bash
ledpack image photo.jpg --raw
```

See [Display and color](../explanation/display-and-color.md) for the background.

## Related pages

- [Update the screen live](update-the-screen-live.md): change the picture without saving it.
- [Device memory](../explanation/device-memory.md): what the backpack keeps after a power cut.
- [Transfer speed](../explanation/transfer-speed.md): how long uploads take.
- [Command line reference](../reference/command-line.md)
