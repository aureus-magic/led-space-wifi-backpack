# Get started

In this tutorial, you connect a computer to the backpack, read its firmware version, store a
picture and a text as two programs, switch between them, and change the brightness. It takes
about 15 minutes. You do not need to install anything except Python.

## Before you begin

You need:

- The backpack and a charged USB power bank.
- A Mac or a Linux computer with 2.4 GHz Wi-Fi.
- Python 3.9 or later. Check it with `python3 --version`.

While the computer is on the backpack's network, it has no internet access over Wi-Fi.

## Get the driver

1. Download the repository:

   ```bash
   git clone https://github.com/aureus-magic/led-space-wifi-backpack.git
   cd led-space-wifi-backpack
   ```

   Without Git, download the ZIP file from the repository page and unpack it.

2. Test the driver. This step does not need the backpack:

   ```bash
   python3 ledpack.py selftest
   ```

   The command prints `selftest ok`.

## Connect to the backpack

1. Plug the backpack's USB cable into the power bank. Wait until the panel shows a picture.
   A backpack without stored programs shows the text "Amusing LED".

2. On the computer, join the Wi-Fi network whose name starts with `YS`, for example
   `YS0123456789`. The default password is `12345678`.

3. Read the device information:

   ```bash
   python3 ledpack.py info
   ```

   The output looks like this:

   ```text
   id_dev   0123456789
   version  EXYW-A#GGMJXZ_V2.7.4#V08
   model    server
   expend   gy
   clock    2000-01-01 00:01:05 (-850298335 s relative to the computer)
   bright   15
   screen   on
   ```

   The clock shows a date in 2000 because the backpack has no clock battery. The next command
   that you send in this tutorial sets the clock to the computer's time.

If the command prints a timeout error, see [Connect to the backpack](how-to/connect-to-the-backpack.md)
and [Troubleshooting](how-to/troubleshooting.md).

## Store a picture

1. Send the test pattern as program 1:

   ```bash
   python3 ledpack.py image examples/test-pattern.ppm
   ```

   The command prints `ok` after 1 to 2 s. The screen shows four quadrants (red, green,
   blue and white), a gray ramp across the middle and a white border.

The backpack stores the picture in its flash memory as program 1. It stays there after a
power cut.

## Store a text

1. Send a yellow text that scrolls from right to left as program 2:

   ```bash
   python3 ledpack.py text "HELLO" --pgm 2 --color ffff00 --anim 0
   ```

2. Watch the screen. The backpack now plays program 1 and program 2 in turn.

## Switch between programs

1. Show only program 1:

   ```bash
   python3 ledpack.py play 1
   ```

   The test pattern appears at once and stays.

2. Play all programs in turn again:

   ```bash
   python3 ledpack.py play all
   ```

## Change the brightness

1. Set the brightness to level 8 of 15:

   ```bash
   python3 ledpack.py light 8
   ```

   The screen becomes darker. Level 8 is about 25 % of the full brightness.

2. Set it back to the maximum:

   ```bash
   python3 ledpack.py light 15
   ```

## Clean up

1. Delete program 2:

   ```bash
   python3 ledpack.py delete 2
   ```

2. Join your usual Wi-Fi network again.

## Next steps

- Install the `ledpack` command and Pillow, so that you can send PNG, JPEG and GIF files of
  any size: see [Quick start](../README.md#quick-start).
- [Show images and animations](how-to/show-images-and-animations.md)
- [Show text and a clock](how-to/show-text-and-clock.md)
- [Update the screen live](how-to/update-the-screen-live.md)
- [Manage programs](how-to/manage-programs.md)
- [How it works](explanation/how-it-works.md)
