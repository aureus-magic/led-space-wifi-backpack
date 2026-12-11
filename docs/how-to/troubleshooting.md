# Troubleshooting

This page lists symptoms of common problems with the backpack and the driver, with causes and fixes.

## Quick table

| Symptom | Cause | Fix |
|---|---|---|
| `no answer` or timeout | Computer is not on the backpack network, wrong host, backpack still booting, or a firewall | [No answer or timeout](#no-answer-or-timeout) |
| `Address already in use` | Another program uses UDP port 9001 | [Address already in use](#address-already-in-use) |
| Error code 3, 6, 7, 9, or 255 | The backpack rejected a command | [Error codes](#error-codes) |
| Black screen after power-up | Daily screen timer and clock at 00:00 | [Black screen after power-up](#black-screen-after-power-up) |
| Dim screen after power-up | Brightness schedule and clock at 00:00 | [Dim screen after power-up](#dim-screen-after-power-up) |
| "Amusing LED" screen | No programs stored | [Amusing LED screen](#amusing-led-screen) |
| Text rejected | Character not in GB2312 | [Text characters rejected](#text-characters-rejected) |
| Image rejected | Linux without Pillow | [Images rejected on Linux](#images-rejected-on-linux) |
| Dark details disappear, or colors look washed out | Gamma correction | [Dark details or washed-out colors](#dark-details-or-washed-out-colors) |
| Computer left the backpack network | Power cut of the backpack | [Computer joined another network](#computer-joined-another-network) |

## No answer or timeout

Check these points in order:

1. The computer is on the backpack network (`YS…`). See [Connect to the backpack](connect-to-the-backpack.md).
2. The host is correct. The default is `192.168.43.1`. If you used `--host`, check the address.
3. The backpack has finished starting. Wait until the panel shows a picture, then a few seconds more for the Wi-Fi network.
4. A firewall does not block inbound UDP on port 9001. The backpack sends its replies to port 9001, so the computer must accept those packets.

The driver tries each command 3 times, 2 s each. On macOS, if the Mac has no network address, the driver then switches Wi-Fi off and on once and tries again. See [Connect to the backpack](connect-to-the-backpack.md).

## Address already in use

The driver sends from local UDP port 9001, because the backpack did not answer packets from other source ports in tests. If another program has the port, the driver cannot start.

1. Stop other `ledpack` runs, for example a loop or a script that is still running.
2. Close any program that uses the same port, for example other tools for the backpack.
3. Run the command again.

## Error codes

| Code | Meaning |
|---|---|
| 3 | The firmware does not support the command. |
| 6 | A data chunk is larger than 1024 B. |
| 7 | Nothing to resume. Seen after `play all`; the driver treats it as success for `play all` and `live --off`. |
| 9 | Unknown data format. |
| 255 | The command failed. The reply has no data, so there is no reason. |

## Black screen after power-up

The clock has no battery. After power-up it restarts at 2000-01-01 00:00. If you set a daily screen-on period with the official app, the backpack applies it to the wrong time and can keep the screen dark.

1. Run `ledpack info`. If it shows a daily screen timer, this is the cause.
2. Run `ledpack power on` to cancel the timer. Or run any command that sets the clock, for example `ledpack settime`.

## Dim screen after power-up

A brightness schedule from the official app also runs from 00:00 after power-up. The backpack can pick a dim entry.

1. Run `ledpack info` to see the schedule.
2. Run `ledpack light 15` (or another level). This cancels the schedule. You can instead set the clock with `ledpack settime`.

## Amusing LED screen

The backpack shows a default "Amusing LED" screen when no programs are stored. Upload one, for example `ledpack image examples/test-pattern.ppm`. See [Show images and animations](show-images-and-animations.md).

## The picture stays after live --off

It should not. `ledpack live --off` removes the live window and sends `play all`. If the area stays black or the picture stays, run `ledpack play all` and check that program 1 holds the picture you expect.

## Text characters rejected

The backpack draws text with a built-in font that covers only GB2312 (ASCII and Chinese). The driver rejects other characters, for example Polish letters. Make an image of the text and show it with `ledpack image`. See [Show text and a clock](show-text-and-clock.md).

## Images rejected on Linux

Without Pillow, Linux accepts only a 64 × 64 binary PPM or an uncompressed 24 or 32-bit BMP. Install Pillow:

```bash
python3 -m pip install pillow
```

Then PNG, JPEG, GIF, and WebP files of any size work.

## Dark details or washed-out colors

The panel shows 32 levels per channel, and its brightness rises linearly with the value. The driver therefore applies a gamma of 1.6 to every picture, like the official app. After this correction, values below 30 (of 255) show as black.

- Dark details disappear: brighten the dark parts of the picture before you send it.
- The picture is already corrected for the panel: send it with `--raw`, so that the driver does not apply the gamma a second time.
- Colors look washed out: check that you did not use `--raw` with an ordinary picture.

```bash
ledpack image corrected.png --raw
```

See [Display and color](../explanation/display-and-color.md).

## Computer joined another network

When the backpack loses power, its network disappears, and the computer can join another known network. If the Mac is on another network, the driver does not touch Wi-Fi: it prints a message, and you join the backpack network by hand. If the Mac has no network address, the driver switches Wi-Fi off and on once so that macOS rejoins. On Linux, join the backpack network by hand. See [Connect to the backpack](connect-to-the-backpack.md).

## Related pages

- [Command line reference](../reference/command-line.md)
- [Limitations](../explanation/limitations.md)
