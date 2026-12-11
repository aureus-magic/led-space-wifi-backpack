# Update the screen live

This guide shows how to change the picture on the screen right away, without saving it and without a blank screen, and how to switch quickly between stored pictures.

## Before you begin

- Connect to the backpack: see [Connect to the backpack](connect-to-the-backpack.md).
- Without installing the driver, run `python3 ledpack.py <command>` from the repository folder instead of `ledpack <command>`.
- At least one program must be stored, and program 1 must exist. For example, run `ledpack image examples/test-pattern.ppm`.

## Show a picture live

1. Run:

   ```bash
   ledpack live photo.png
   ```

   The picture appears in about 0.5 to 0.6 s. The screen does not go blank, and nothing is written to the flash memory.

The live picture is a window over program 1. You see it only while program 1 plays. If the backpack has several programs, run `ledpack play 1` so that program 1 stays on the screen.

The window stays through `play all` and through turning the screen off and on with `ledpack power`. It disappears when the backpack loses power (program 1 stays) and when you upload a program (seen with `image`).

## Update a part of the screen

1. Give a rectangle with `--rect X Y W H`. For a 16 × 16 icon in the middle:

   ```bash
   ledpack live icon.png --rect 24 24 16 16
   ```

   The picture is scaled to fit the rectangle and keeps its proportions. The rectangle must lie inside the 64 × 64 screen. A full 64 × 64 update takes about 0.5 to 0.6 s. A 16 × 16 update takes about 0.05 to 0.15 s.

## Trade colors for speed

1. Use `--bits` to set the bits per color channel (1 to 5, default 5):

   ```bash
   ledpack live icon.png --rect 24 24 16 16 --bits 1
   ```

   `--bits 1` gives 8 colors: a full-screen update then takes 0.11 to 0.2 s instead of 0.5 to 0.6 s. `--bits 3` gives 512 colors and takes 0.34 to 0.45 s. The panel shows at most 32 levels per channel, so more than 5 bits would have no effect.

Image input rules (formats, scaling, Pillow) are the same as in [Show images and animations](show-images-and-animations.md). For `live`, the target size is the rectangle: without Pillow and outside macOS, a PPM or BMP file must have exactly the size of the rectangle.

## Remove the live window

1. Run:

   ```bash
   ledpack live --off
   ```

   The driver shrinks the window to 0 × 0 and sends `play all`. The backpack does not redraw the area that the window covered by itself: without `play all` the area stays black or keeps parts of the window.

## Switch quickly between pictures

For the fastest switching, store each picture as a program once, then switch between programs.

1. Upload the pictures:

   ```bash
   ledpack image frame1.png --pgm 1
   ledpack image frame2.png --pgm 2
   ledpack image frame3.png --pgm 3
   ```

2. Switch:

   ```bash
   ledpack play 2
   ```

   The picture changes in 28 to 88 ms. `play N` is not written to the flash memory, so you can switch as often as you want.

Example loop that cycles through three programs twice per second:

```bash
while true; do
  for n in 1 2 3; do
    ledpack play $n
    sleep 0.5
  done
done
```

Each `ledpack` call starts Python, which adds startup time to the switch.

After `play N`, the backpack stays on program N until you change it. Run `ledpack play all` to return to the normal cycle.

## Related pages

- [Manage programs](manage-programs.md)
- [Transfer speed](../explanation/transfer-speed.md)
- [Device memory](../explanation/device-memory.md)
- [Command line reference](../reference/command-line.md)
