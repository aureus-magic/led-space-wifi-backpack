# Manage programs

This guide shows how to choose which stored program plays, set a daily schedule, delete programs, and change brightness and screen power.

## Before you begin

- Connect to the backpack: see [Connect to the backpack](connect-to-the-backpack.md).
- Without installing the driver, run `python3 ledpack.py <command>` from the repository folder instead of `ledpack <command>`.

The backpack stores programs numbered 1 to 125 and plays them in number order. Missing numbers are skipped. The commands `image`, `text`, and `clock` write a program with `--pgm N` (default 1). See [Device memory](../explanation/device-memory.md) for storage limits.

The backpack cannot list its stored programs. Keep your own list of what you stored in each number.

## Play one program

1. Run:

   ```bash
   ledpack play 2
   ```

   Program 2 plays and stays on the screen until you change it (the driver asks for 32767 s, about 9 hours, like the official app). The setting is not saved: after a power cut the backpack plays all programs again.

2. To play it for a limited time and then return to the normal change, add one of:

   ```bash
   ledpack play 2 --seconds 5
   ledpack play 2 --loops 3
   ```

   Use `--seconds` or `--loops`, not both. The range is 1 to 65535.

## Play all programs again

1. Run:

   ```bash
   ledpack play all
   ```

   The backpack starts from the program numbered one below the current one, and wraps around. At the first program, it starts from the last one. Missing numbers are skipped.

2. To jump to the next program right away, run `ledpack play next`. The normal change continues from there. This also ends `play N`.

## Set a daily schedule

A schedule changes the order and the time of programs without uploading them again.

1. Run:

   ```bash
   ledpack order 3 1 2:20
   ```

   The backpack plays program 3, then 1, then 2, and repeats. Each program plays 10 s, except program 2, which plays 20 s (`:S` sets the seconds). Use `--seconds S` to change the default time.

2. Check the result. The first program of the list starts right after you send the command (within about 1 s).

3. To end the schedule, run:

   ```bash
   ledpack order off
   ```

   The backpack returns to playing all programs in number order.

Facts about schedules:

- The schedule repeats every day and survives a power cut. Only `order off` ends it.
- The schedule times replace the times stored in the programs.
- A gap, a missing program, or the end of the schedule falls back to the normal order from program 1.
- A schedule holds up to 18,000 segments per day, so the average segment must last at least 4.8 s (86,400 s / 18,000). The driver rejects shorter times before it sends anything.
- `play N` takes priority over the schedule. `play all`, `play next`, and uploading a program that is in the schedule do not end the schedule: after one program the schedule takes over again.

## Delete programs

1. Delete one or more programs:

   ```bash
   ledpack delete 2 5
   ```

2. To delete all programs:

   ```bash
   ledpack clear --yes
   ```

   This cannot be undone. Without `--yes`, the driver refuses. With no programs stored, the backpack shows its default "Amusing LED" screen.

## Insert a black pause

1. Run:

   ```bash
   ledpack blank 3 500
   ```

   After every 3 programs, the screen goes black for 500 ms. Ranges: N 1 to 255, MS 1 to 2147483647. `ledpack blank 0 0` turns the pause off.

## Show the firmware version screen

1. Show the screen with the firmware version in place of the programs:

   ```bash
   ledpack idscreen on
   ```

2. Return to the programs:

   ```bash
   ledpack idscreen off
   ```

## Change brightness

1. Run:

   ```bash
   ledpack light 8
   ```

   The levels are 1 to 15 and relative: 15 is 100 %, 8 is about 25 %, and 1 is about 6.6 %.

Brightness is saved and survives a power cut. The backpack probably writes it to flash, so do not change it often, for example automatically every few seconds. The driver skips the write when the value is already set. `light` also cancels a brightness schedule that the official app set.

## Turn the screen on or off

1. Run:

   ```bash
   ledpack power off
   ```

   The screen goes dark. The backpack keeps running and still draws current.

2. To turn the screen on, run `ledpack power on`. This also cancels a screen-on timer that the official app set.

## Read the state

- `ledpack info` prints the device ID, firmware version, model, clock, brightness, and screen state. It also shows daily timers when they are set.
- `ledpack get NAME` reads one value. The names are listed with `ledpack get -h`.

## Related pages

- [Update the screen live](update-the-screen-live.md)
- [Troubleshooting](troubleshooting.md)
- [Command line reference](../reference/command-line.md)
