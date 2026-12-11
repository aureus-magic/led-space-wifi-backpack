# Display and color

This page explains what the 64 × 64 panel shows, how many colors and brightness levels it has, and how the firmware handles brightness, text and effects. Statuses refer to the reference unit (firmware `EXYW-A#GGMJXZ_V2.7.4#V08`); other units may differ.

## Panel geometry

| Property | Value | Status |
|---|---|---|
| Resolution | 64 × 64 pixels, RGB | Verified |
| Scan | 1/32 (two halves of 32 rows) | Verified |
| LED pitch | 3.75 mm | Verified (printed on the panel PCB) |
| LED package | 2121 (2.1 × 2.1 mm) | Verified |
| Visible emitting area | about 1–1.5 mm square per LED | Verified (ruler) |
| Lit part of the surface | about 7–16 % | Inferred |
| Color order | red, green, blue; channels not swapped | Verified |

The LEDs sit on a 3.75 mm grid, but each one emits light from a window of only about 1–1.5 mm. The rest of the surface is black. That is why single dots look very bright while the panel as a whole has a low average luminance. A phone camera sees the dots as burnt-out spots, which makes brightness measurements difficult (see [Luminance](#luminance)).

## Color depth

The backpack accepts 1 to 8 bit planes per color channel, but it shows only the 5 most significant bits of each channel.

| Property | Value | Status |
|---|---|---|
| Levels per channel | 32 | Verified |
| Colors | 32,768 | Verified |
| Planes 6–8 | accepted and ignored | Verified |

Test method: the left half of the screen held the value 2^k and the right half held 0. Values 128 and 8 were clearly visible. Values 4, 2 and 1 looked the same as 0. Sending more than 5 planes only wastes time. See [Transfer speed](transfer-speed.md).

The column drivers have no built-in PWM, so the controller board must produce the shades itself, most likely with bit-angle modulation (Inferred).

## The response is linear, so the sender applies gamma

The firmware does not correct gamma. Light output is proportional to the 5-bit code. Two independent measurements agree.

**Null method.** In one camera frame, a 50 % checkerboard (every second LED at code 31) was compared with solid fields. A paper diffuser hid the individual dots.

| Model | Code of the solid field that matches the checkerboard |
|---|---|
| Linear | 15.5 |
| Measured | 15.6 (exponent 1.01) |
| Gamma 1.6 | 20.1 |
| Gamma 2.2 | 22.6 |

**Exposure as a light meter.** Light relative to code 31, with the black level subtracted:

| Code | 1 | 2 | 3 | 4 | 6 | 8 | 11 | 16 | 22 | 31 |
|---|---|---|---|---|---|---|---|---|---|---|
| Measured | 0.045 | 0.081 | 0.137 | 0.149 | 0.217 | 0.283 | 0.376 | 0.535 | 0.719 | 1 |
| Linear (code / 31) | 0.032 | 0.065 | 0.097 | 0.129 | 0.194 | 0.258 | 0.355 | 0.516 | 0.710 | 1 |

A separate check on solid fields gave the same result: going from code 1 to code 8 raises the light about 8 times, where gamma 2.2 would give about 97 times.

Because the panel is linear, the sender must apply gamma. The official app applies gamma 1.6 before it cuts the image into bit planes, and the driver does the same (use `--raw` to skip it).

Gamma 2.2 (faithful sRGB) is a poor choice at 5 bits. Dark input values below about 70 (of 255) collapse to codes 0 or 1, so dark tones merge. Gamma 1.6 keeps more of them.

## Brightness levels

`ledpack light 1..15` sets 15 brightness levels. The table shows the light output of white relative to level 15, measured through a paper diffuser.

| Level | 15 | 14 | 13 | 12 | 11 | 10 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| % of maximum | 100 | 83 | 67 | 55 | 45 | 37 | 30 | 25 | 19 | 16 | 15 | 11.5 | 9.8 | 7.6 | 6.6 |

Status: Verified (camera through a paper diffuser). The steps are roughly geometric (about × 1.2 per level from 15 down to 7) and flatten below that. The darkest level gives about 1/15 of the maximum. A measurement without the diffuser gave similar values (level 8 about 23 %).

A brightness change is a jump with no fade. The device probably writes each change to flash, so do not change brightness automatically every few seconds. See [Device memory](device-memory.md).

## Luminance

White at full brightness is probably about 100–300 cd/m² (Inferred, uncertainty about a factor of 2).

Absolute values are uncertain because a phone camera cannot measure them reliably here:

- The LED dots are burnt out in the image (7–17 % of the panel pixels are saturated).
- The phone changes its tone curve and lifts shadows depending on the scene. A white wall that should stay constant appeared to vary by more than a factor of 2.
- A paper diffuser removes the dots, but its transmittance (assumed 0.2–0.35) is not known exactly.

A direct reading without the diffuser gave about 19 cd/m². That value is far too low and is discarded. An accurate number needs a luxmeter or luminance meter.

## Timing of changes

| Event | Time from command to visible change | Notes |
|---|---|---|
| `power off` / `power on` | 160–220 ms | Single-frame cut |
| `light 15` to `light 1` | 130–195 ms | Jump, no fade |
| `play N` of a stored program | 28–88 ms | See [Transfer speed](transfer-speed.md) |

All times were measured with a camera at a resolution of about 33 ms.

A change from one program to the next is an instant cut of the whole screen in one camera frame. There is no fade or slide between programs. Effects inside a program (see below) are separate.

## Effect speed

The `--speed` option sets the speed of an entry effect. Measured on continuous scrolling to the left (`--anim 0`):

| `--speed` | 1 | 5 | 10 (app default) | 20 | 40 |
|---|---|---|---|---|---|
| Speed (px/s) | 3.3 | 6.2 | 13.8 | about 83 | about 83 |

The scale is not linear. Above about 16–20 it reaches a maximum of about 83 px/s, which moves the text across 64 px in about 0.8 s. Status: Verified.

Several entry effects exist in the firmware that the official app does not offer (for example reveal effects and blinking). The [command-line reference](../reference/command-line.md) lists the effects that the driver accepts. Effects 11, 12 and 26 showed nothing within 4 s; they may be very slow. They are not accepted by the driver.

## Text and fonts

The backpack draws text itself with built-in fonts.

| Option | Result | Status |
|---|---|---|
| `--size 16`, `24`, `32` | Three font sizes; 32 is slightly larger than 24 | Verified |
| `--size 12` | Looks the same as 16 | Verified |
| `--size 0` | Automatic: the largest font that fits the screen width | Verified |
| `--align left` / `right` | Text at the left or right edge, centered vertically | Verified |
| `--bg RRGGBB` | Background color only behind the text (a rectangle around the letters); the rest of the panel stays black | Verified |

Other facts:

- Text uses the GB2312 character set. ASCII and Chinese characters work. Polish and other accented letters can not be encoded, and the driver rejects them with a message. To show them, draw the text as an image.
- Long text wraps by character, not by word. A line can break inside a word.
- Text colors are sent as red, green, blue.
- All 16 border types (`--border 1..16`) show something: dashed, dotted, running segments or blinking frames.

## Animation frame delays

Animation frame delays are in milliseconds. A delay list of `100 100` switches every 100 ms, and `50 150` gives a cycle of about 200 ms where each animation frame keeps its own time (Verified). Pages without delays (a slideshow) change every `--stay` seconds (measured: 1.00 s with `--stay 1`).

The official Android app sends the delay multiplied by 10/8, so GIFs shown by the app run 25 % slow (Inferred from the app code and measured delays). The driver sends the delay unchanged. The shortest working animation frame time is not measured.

## See also

- [Transfer speed](transfer-speed.md)
- [Device memory](device-memory.md)
- [Limitations](limitations.md)
