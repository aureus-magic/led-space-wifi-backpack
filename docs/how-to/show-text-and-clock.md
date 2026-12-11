# Show text and a clock

This guide shows how to show text drawn by the backpack, replace it quickly, and show a clock.

## Before you begin

- Connect to the backpack: see [Connect to the backpack](connect-to-the-backpack.md).
- Without installing the driver, run `python3 ledpack.py <command>` from the repository folder instead of `ledpack <command>`.

## Show text

1. Run:

   ```bash
   ledpack text "HELLO" --color ffff00
   ```

   The command prints `ok`. The backpack draws the text with its built-in font in yellow and stores it as program 1.

The backpack's font covers only the GB2312 character set: ASCII and Chinese characters. The driver rejects other characters, for example Polish letters. To show such text, draw it in an image program and send the image: see [Show images and animations](show-images-and-animations.md).

## Text options

| Option | Meaning | Default |
|---|---|---|
| `--size` | Font size: 0, 12, 16, 24, or 32. 0 fits the text to the screen. 12 looks the same as 16. | 16 |
| `--color RRGGBB` | Text color in hex. | `ff0000` (red) |
| `--bg RRGGBB` | Background color. It fills only the area behind the text, not the whole screen. | `000000` |
| `--align` | `left`, `center`, or `right`. | `center` |
| `--pgm N` | Program number, 1 to 125. | 1 |
| `--anim N` | Entry effect. | 1 (immediate) |
| `--speed 1..255` | Effect speed. | 10 |
| `--stay 0..255` | Seconds the text stays. | 3 |
| `--border 0..16` | Border style. | 0 (none) |
| `--loops N`, `--seconds S` | How long the program plays. | 1 loop |

The most used `--anim` values:

| Value | Effect |
|---|---|
| 0 | Continuous scroll to the left |
| 1 | Immediate |
| 2 / 3 | Slide in from the right / from the left |
| 4 / 5 | Slide in from the bottom / from the top |
| 16 / 17 | Curtain to the center / from the center |
| 27 | Continuous scroll to the right |
| 30 | Blink |

The full list of effects and borders is in the [command line reference](../reference/command-line.md).

## Scroll long text

1. Use effect 0:

   ```bash
   ledpack text "Hello, this text scrolls across the screen" --anim 0 --speed 10
   ```

   The text enters from the right and scrolls to the left without stopping. Use `--anim 27` to scroll to the right. A higher `--speed` scrolls faster: 13.8 px/s at the default 10, and the maximum of about 83 px/s from about 20. See [Display and color](../explanation/display-and-color.md#effect-speed).

## Replace text in place

Use `--update` to change the text of a stored program quickly.

1. Store a first text:

   ```bash
   ledpack text "12" --pgm 2
   ```

2. Replace it:

   ```bash
   ledpack text "13" --update --pgm 2
   ```

   The change takes about 0.3 s and the screen does not go blank. `--update` replaces the first item of the program. If that item is an image, the text replaces the image. The change is saved, so it stays after a power cut.

`--update` ignores `--loops` and `--seconds`.

## Show a clock

1. Run:

   ```bash
   ledpack clock "{hh}:{mm}" --color 00ff00
   ```

   The backpack shows the time, for example `14:05`, and updates it by itself.

The format accepts these tokens. All other characters are shown as text.

| Token | Value |
|---|---|
| `{YYYY}` | Year, 4 digits |
| `{YY}` | Year, 2 digits |
| `{MM}` | Month |
| `{DD}` | Day |
| `{hh}` | Hours |
| `{mm}` | Minutes |
| `{ss}` | Seconds |

Example with a date:

```bash
ledpack clock "{DD}.{MM}.{YYYY}" --size 12
```

The clock command takes the program options (`--pgm`, `--anim`, `--speed`, `--stay`, `--border`, `--loops`, `--seconds`), `--size`, and `--color`.

## Set the clock

The backpack clock has no battery. After every power-up it restarts at 2000-01-01 00:00 and then runs about 0.1 % slow (about 3.6 s per hour).

Every command except `info`, `get`, `live`, and `play` first sets the backpack clock to the computer's time. To set only the clock, run:

```bash
ledpack settime
```

Set the clock after every power-up if you use the clock program, or any daily timer that you set with the official app. If the clock is wrong, a daily screen timer can keep the screen dark: see [Troubleshooting](troubleshooting.md).

## Related pages

- [Manage programs](manage-programs.md)
- [Command line reference](../reference/command-line.md)
